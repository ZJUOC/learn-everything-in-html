(() => {
  const modes = document.querySelectorAll('.mode-btn');
  function syncButtons(mode) {
    modes.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.m === mode)));
  }
  syncButtons(document.querySelector('.mode-btn.active').dataset.m);
  window.v3Hooks.onMode.push(syncButtons);
  if (location.hash) window.addEventListener('load', () => {
    if (location.hash) scrollToAnchorTarget(location.hash);
  }, {once:true});
  const routes = document.getElementById('study-routes');
  const tasks = [...document.querySelectorAll('main .transfer-task')];
  if (!routes) return;
  if (routes.dataset.first) {
    const book = document.getElementById(routes.dataset.first).closest('article');
    const sections = [...document.querySelectorAll('article h3.transfer-core')];
    const bookmark = `reading:${location.pathname}`;
    const saved = safeGetPref(bookmark);
    const resumeAt = sections.find(h => h.id === saved);
    if (resumeAt) {
      const link = document.createElement('a');
      link.className = 'read-on';
      link.href = '#' + saved;
      link.textContent = '接着读 · ' + resumeAt.textContent.trim();
      (document.querySelector('.course-lead-line') || document.querySelector('main h1') || book).insertAdjacentElement('afterend', link);
    }
    let last = saved;
    let delay;
    window.addEventListener('scroll', () => {
      clearTimeout(delay);
      delay = setTimeout(() => {
        const here = sections.findLast(h => h.getBoundingClientRect().top <= 150);
        if (here && here.id !== last && here.closest('article').getBoundingClientRect().bottom >= 150) {
          last = here.id;
          safeSetPref(bookmark, last);
        }
      }, 350);
    }, {passive:true});
  }
  if (!tasks.length) return;
  const toolbar = document.createElement('div');
  toolbar.className = 'study-progress';
  toolbar.innerHTML = '<output></output><button type="button">继续练习</button><button type="button">重练清单</button>';
  routes.after(toolbar);
  const [resume, retry] = toolbar.querySelectorAll('button');
  const practice = tasks.filter(t => t.dataset.role !== 'blind');
  const states = new Map();
  const key = task => `study:${location.pathname}:${task.id}`;
  const jump = task => scrollToAnchorTarget('#' + task.id);
  const pending = task => states.get(task) === 'retry';
  const labels = {help:'看过提示', retry:'已加入重练', seen:'已跟读', pass:'首次独立写对', fixed:'再练通过'};
  function report() {
    const count = state => tasks.filter(t => states.get(t) === state).length;
    const left = tasks.filter(pending).length;
    toolbar.querySelector('output').textContent = `跟读 ${count('help') + count('seen')} · 首次独立 ${count('pass')} · 再练通过 ${count('fixed')} · 待重练 ${left}`;
    retry.disabled = !left;
    resume.disabled = !practice.some(t => !states.has(t));
  }
  resume.onclick = () => jump(practice.find(t => !states.has(t)));
  retry.onclick = () => {
    const task = tasks.find(pending);
    task.querySelectorAll('details').forEach(d => d.open = false);
    jump(task);
  };
  function addClock(task, answer) {
    const clock = document.createElement('div');
    clock.className = 'study-actions';
    clock.innerHTML = '<button type="button">开始计时</button><span></span>';
    task.querySelector('h4,h3').after(clock);
    const start = clock.querySelector('button');
    const text = clock.querySelector('span');
    const length = Number(task.dataset.minutes) * 60;
    text.textContent = `${length / 60} 分钟`;
    let timer;
    start.onclick = () => {
      const end = Date.now() + length * 1000;
      start.disabled = true;
      function tick() {
        const seconds = Math.max(0, Math.ceil((end - Date.now()) / 1000));
        text.textContent = seconds ? `剩余 ${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,'0')}` : '时间到，请停笔核对';
        if (!seconds) clearInterval(timer);
      }
      timer = setInterval(tick, 1000);
      tick();
    };
    answer.addEventListener('toggle', () => {
      if (answer.open) {
        clearInterval(timer);
        clock.hidden = true;
      }
    });
  }

  function addScores(task, answer) {
    const scores = document.createElement('fieldset');
    scores.className = 'study-scores';
    scores.innerHTML = '<legend>按卷面自评</legend>';
    const max = task.dataset.points.trim().split(/\s+/).map(Number);
    const skills = task.dataset.skills.trim().split(/\s+/);
    const inputs = max.map((points, i) => {
      const label = document.createElement('label');
      label.innerHTML = `第 ${i+1} 问 <input type="number" required min="0" max="${points}"> / ${points}`;
      scores.append(label);
      return label.querySelector('input');
    });
    const total = document.createElement('output');
    scores.append(total);
    scores.oninput = () => {
      if (!inputs.every(el => el.validity.valid)) {
        total.textContent = '请逐项填写范围内的整数';
        return;
      }
      const lost = inputs.findIndex((el, i) => el.valueAsNumber < max[i]);
      total.textContent = `自评 ${inputs.reduce((n, el) => n + el.valueAsNumber, 0)} / ${max.reduce((a,b) => a+b)} 分`;
      if (lost < 0) return;
      const drill = practice.find(t => t.dataset.role === 'drill' && t.dataset.skills.split(/\s+/).includes(skills[lost]));
      if (!drill) return;
      const link = document.createElement('a');
      link.href = '#' + drill.id;
      link.textContent = `回练第 ${lost+1} 问 →`;
      total.append(' · ', link);
    };
    answer.querySelector('.det-inner').append(scores);
  }

  tasks.forEach((task, i) => {
    const saved = safeGetPref(key(task));
    if (Object.hasOwn(labels, saved)) states.set(task, saved);
    const answer = task.querySelector(':scope > details[data-kind=full]') || task.querySelector(':scope > details:last-of-type');
    if (!answer) return;
    if (task.dataset.minutes) addClock(task, answer);
    if (task.dataset.points) addScores(task, answer);
    const controls = document.createElement('div');
    controls.className = 'study-actions';
    controls.innerHTML = '<output></output><button type="button"></button><button type="button">留着重练</button><button type="button"></button>';
    task.append(controls);
    const [submit, wrong, next] = controls.querySelectorAll('button');
    const target = tasks[i + 1]?.dataset.role !== 'blind' ? tasks[i + 1] : null;
    next.textContent = target ? '下一练 →' : '回到目录';
    next.onclick = () => jump(target || routes);
    let submitted = false;
    answer.id ||= task.id + '-solution';
    function render() {
      const status = states.get(task);
      controls.querySelector('output').textContent = submitted ? '请对照解答自评' : (labels[status] || '');
      submit.textContent = submitted ? '核对正确' : status === 'pass' || status === 'fixed' ? '再核对' : '已写完，核对';
    }
    function mark(state) {
      states.set(task, state);
      safeSetPref(key(task), state);
      render();
      report();
    }
    // 先交卷再核对，才可记为首次独立。看过的题只计订正。
    task.querySelectorAll('details').forEach(d => d.addEventListener('toggle', () => {
      if (d.open && !submitted && !states.has(task)) mark(d === answer ? 'seen' : 'help');
    }));
    submit.onclick = () => {
      if (submitted) {
        submitted = false;
        mark(states.has(task) && states.get(task) !== 'pass' ? 'fixed' : 'pass');
      } else {
        submitted = true;
        if (!states.has(task)) safeSetPref(key(task), 'seen');
        answer.open = true;
        render();
        jump(answer);
      }
    };
    wrong.onclick = () => { submitted = false; mark('retry'); };
    render();
  });
  report();
})();
