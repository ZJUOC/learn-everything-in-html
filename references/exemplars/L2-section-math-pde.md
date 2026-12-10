# L2 中观完整小节范本 · 数学推导与方程求解型（无省略原文）

> **架构层级**：L2 中观小节层（摘自《偏微分方程》6.1 节，零省略号原貌）。
> **重点体会**：① 开篇 3 句把“持续外力”化成“瞬时冲量叠加”的物理画面；② 先练例题手感、再补深度直觉段、再落正式定理与零跳步证明；③ 蓝色结论块固定操作三步；④ 玫瑰红易错块精准打在学生最易写反的上下限与教材印错上；⑤ 边缘教材题与证明折叠兜底。

---

```markdown
### 6.1 含外力项的波动方程：Duhamel 原理 {#duhamel-principle}

如果琴弦在运动过程中一直受到外力 $f(x,t)$ 推动，怎么办？把持续作用的外力切成无数个极短时段 $[\tau,\tau+\mathrm{d}\tau]$ 上的瞬时冲量：每个时刻 $\tau$ 注入的冲量在剩余时长 $t-\tau$ 内按齐次波自由传播，再把 $\tau\in[0,t]$ 全部叠加起来，就化成了特征三角形上的二重积分 $\frac{1}{2a}\int_0^t\int_{x-a(t-\tau)}^{x+a(t-\tau)}f(\xi,\tau)\,\mathrm{d}\xi\,\mathrm{d}\tau$。先算一道教材例题把定限和换元手感练熟，再看背后的物理直觉与严格证明。

::: {.block .example}

**例 21 · 非齐次无界弦受外力强迫振动（教材 §2.1 受迫振动例题）**

求解零初值受迫振动定解问题：

$$\begin{cases} u_{tt} = u_{xx} + t\sin x & (-\infty<x<\infty,\ t>0),\\ u|_{t=0} = 0,\qquad u_t|_{t=0} = 0 & (-\infty<x<\infty). \end{cases}$$

**思路。** 方程波速 $a=1$，初值全为零，外力项为 $f(x,t)=t\sin x$。套用下面定理 4，把解写为特征三角形 $G(x,t)$ 上的二重积分，先积空间变量 $\xi$ 再积时间层 $\tau$。

**解。**

**套用 Duhamel 特征三角二重积分公式。**

$$u(x,t) = \frac{1}{2}\int_0^t\!\!\int_{x-(t-\tau)}^{x+(t-\tau)} \tau\sin\xi\,\mathrm{d}\xi\,\mathrm{d}\tau.$$

**先算内层空间积分。** 利用和差化积 $\cos(x-\delta)-\cos(x+\delta)=2\sin x\sin\delta$：

$$\int_{x-(t-\tau)}^{x+(t-\tau)}\sin\xi\,\mathrm{d}\xi = \cos\big[x-(t-\tau)\big] - \cos\big[x+(t-\tau)\big] = 2\sin x\,\sin(t-\tau).$$

**再算外层时间积分。** 代回外层积分（因子 $\frac{1}{2}$ 与 $2$ 约去），分部积分求 $\int_0^t\tau\sin(t-\tau)\,\mathrm{d}\tau$：

$$\begin{aligned}
u(x,t) &= \sin x\int_0^t \tau\sin(t-\tau)\,\mathrm{d}\tau \\
&= \sin x\left[\tau\cos(t-\tau)\Big|_0^t - \int_0^t\cos(t-\tau)\,\mathrm{d}\tau\right] = \sin x\,(t-\sin t).
\end{aligned}$$

**检验。** 求偏导得 $u_{tt}=\sin x\sin t$，$u_{xx}=-\sin x(t-\sin t)$，故 $u_{tt}-u_{xx}=t\sin x$；代入 $t=0$ 得 $u(x,0)=0$，$u_t(x,0)=\sin x(1-\cos 0)=0$，完全满足。

:::

为什么一个持续作用的外力 $f(x,t)$ 会化作特征三角形上的二重积分？物理直觉极其清晰：把 $[0,t]$ 期间持续作用在弦上的外力 $f(x,\tau)$ 切分成无穷多个极短时段 $[\tau,\tau+\mathrm{d}\tau]$ 上的**瞬时冲量**。在时刻 $\tau$，这段外力给静止弦瞬间注入了一个微元初速度 $f(x,\tau)\,\mathrm{d}\tau$（初位移仍为零）；随后从 $\tau$ 到 $t$ 的 $t-\tau$ 时长内，这股扰动就按**齐次波动方程**自由传播。由线性叠加原理，把 $\tau$ 从 $0$ 到 $t$ 所有瞬间冲量的自由演化结果全部积分起来，就得到零初值受迫振动的精确解！

::: {.block .theorem}

**定理 4 · Duhamel 齐次化原理与非齐次 d'Alembert 公式**

1. **无界波动方程形式**：设 $f,\ f_x$ 连续，且对每一参数 $\tau\ge 0$，函数 $w(x,t;\tau)$ 满足从时刻 $\tau$ 出发的齐次波动方程初值问题（以 $f(x,\tau)$ 为初速度）：
   $$\begin{cases} w_{tt} = a^2 w_{xx} & (t>\tau,\ x\in\mathbb{R}),\\ w|_{t=\tau} = 0, \qquad w_t|_{t=\tau} = f(x,\tau) & (x\in\mathbb{R}). \end{cases}$$
   则由时间积分构造的函数 $u(x,t)=\displaystyle\int_0^t w(x,t;\tau)\,\mathrm{d}\tau$ 是零初值非齐次波动问题 $u_{tt}=a^2u_{xx}+f(x,t),\ u|_{t=0}=u_t|_{t=0}=0$ 的古典解。结合定理 2 写出演化时长为 $t-\tau$ 的解 $w(x,t;\tau)=\dfrac{1}{2a}\int_{x-a(t-\tau)}^{x+a(t-\tau)}f(\xi,\tau)\,\mathrm{d}\xi$，叠加一般初值即得**非齐次 d'Alembert 公式**：
   $$\begin{aligned}
   u(x,t) &= \frac{1}{2}\big[\varphi(x+at)+\varphi(x-at)\big] + \frac{1}{2a}\int_{x-at}^{x+at}\psi(s)\,\mathrm{d}s \\
          &\quad + \frac{1}{2a}\int_0^t\!\!\int_{x-a(t-\tau)}^{x+a(t-\tau)}f(\xi,\tau)\,\mathrm{d}\xi\,\mathrm{d}\tau.
   \end{aligned}$$
2. **热传导与有限区间同理推论**：只要把方程和齐次边界照搬给 $w(x,t;\tau)$——例如对热传导方程 $u_t=a^2u_{xx}+f$ 取 $w_t=a^2w_{xx},\ w|_{t=\tau}=f(x,\tau)$；对有限弦带齐次边界取 $w|_{x=0}=w|_{x=l}=0$——积分 $u(x,t)=\displaystyle\int_0^t w(x,t;\tau)\,\mathrm{d}\tau$ 同样精确求解对应的零初值非齐次定解问题。

:::

**证明。** 验证 $u(x,t)=\int_0^t w(x,t;\tau)\,\mathrm{d}\tau$ 满足初值与非齐次方程。显然 $u(x,0)=0$。应用含参变上限积分求导法则，并代入 $w(x,t;t)=0$：

$$u_t(x,t) = w(x,t;t) + \int_0^t w_t(x,t;\tau)\,\mathrm{d}\tau = \int_0^t w_t(x,t;\tau)\,\mathrm{d}\tau,$$

由此立刻看出 $u_t(x,0)=0$。再对 $t$ 求一次偏导，代入 $w_t(x,t;t)=f(x,t)$ 与 $w_{tt}=a^2w_{xx}$：

$$\begin{aligned}
u_{tt}(x,t) &= w_t(x,t;t) + \int_0^t w_{tt}(x,t;\tau)\,\mathrm{d}\tau \\
&= f(x,t) + \int_0^t a^2 w_{xx}(x,t;\tau)\,\mathrm{d}\tau = f(x,t) + a^2 u_{xx}(x,t).
\end{aligned}$$

若问题还带有齐次边界（如 $w|_{x=0,l}=0$），由于该边界对所有 $\tau\in[0,t]$ 成立，沿 $\tau$ 积分后 $u$ 自动保持齐次边界。最后由线性叠加原理加上自由振动解，即得非齐次 d'Alembert 公式。证毕。

::: {.block .result}

**结论 14 · 特征三角二重积分定限步骤**

计算非齐次波动方程外力项 $u_{\text{外力}}(x,t)=\dfrac{1}{2a}\displaystyle\int_0^t\!\!\int_{x-a(t-\tau)}^{x+a(t-\tau)}f(\xi,\tau)\,\mathrm{d}\xi\,\mathrm{d}\tau$ 时，固定按以下三步定限与化简：

1. **先写外层时间层 $\tau$**：从 $0$ 积到当前时刻 $t$，绝不反写。
2. **再写内层空间段 $\xi$**：在高度为 $\tau$ 的水平截线上，距顶点 $(x,t)$ 还剩演化时长 **$t-\tau$**，故左右特征半径为 **$a(t-\tau)$**，积分限必为 $[x-a(t-\tau),\ x+a(t-\tau)]$。
3. **巧用换元简化外层积分**：
   - 当 $f$ 仅含 $\xi$（定常外力）或外层出现 $(t-\tau)$ 的多项式/三角函数时，令 $s=t-\tau\in[0,t]$，立刻把双变量差化为单变量 $s$；
   - 若 $f(\xi)$ 是关于 $\xi$ 的多项式（如 $\xi,\ \xi^2$），展开 $(x+as)^n-(x-as)^n$ 时奇偶次项自动消去一半，心算极快。

:::

::: {.block .warning}

**易错 · 积分上下限写错、顺序颠倒或漏乘 $\dfrac{1}{2a}$**

- **错误做法**：(1) 把内层积分限误写成 $[x-a\tau,\ x+a\tau]$；(2) 把前面系数 $\dfrac{1}{2a}$ 漏成 $\dfrac{1}{2}$ 或漏掉波速 $a$；(3) 遇到外力带负号（如 $u_{tt}=a^2u_{xx}-\sin x$）时，因内层 $-\cos\xi$ 的符号绕晕，把外力解算成正号 $+\dfrac{1}{a^2}\sin x(1-\cos at)$（部分教材书末答案也在此处印错！）。
- **错在哪**：时刻 $\tau$ 发出的冲量要走的时间是**剩余时长 $t-\tau$**，不是已经过去的 $\tau$：当 $\tau=t$（刚注入的冲量）时，传播半径必须缩成 $0$，而不是 $at$！
- **正确做法**：写完积分限先代两个端点秒检——$\tau=t$ 时上下限必须重合于 $x$，$\tau=0$ 时上下限必须展开为 $x\pm at$；算完后务必算一次 $u_{tt}-a^2u_{xx}$，直接把符号和系数 $\frac{1}{a^2}$ 验证到位。

:::

<details><summary>更多课本习题 · 作业 2 习题二 6、8、9</summary>

1. **教材习题二 6（非齐次无界弦求解与答案纠错）**：
   - (1) $u_{tt}=a^2 u_{xx}-\sin x$，$u|_{t=0}=\cos x$，$u_t|_{t=0}=x$。
     **方法与答案**：由 d'Alembert + Duhamel 得 $u(x,t)=\cos x\cos(at)+xt-\dfrac{1}{a^2}\sin x\big(1-\cos(at)\big)$。**【教材勘误】** 警惕部分教材书末答案把外力贡献误印作 $+\dfrac{1}{a^2}\sin x\big(1-\cos(at)\big)$，直接求导回代 $u_{tt}-a^2u_{xx}=-\sin x$ 可立刻证实**负号**正确。
   - (2) $u_{tt}=u_{xx}+t\sin x$，$u|_{t=0}=0$，$u_t|_{t=0}=\sin x$。
     **方法与答案**：叠加例 21 的外力项与齐次初速度贡献 $\sin x\sin t$，得 $u(x,t)=\sin x(t-\sin t)+\sin x\sin t=t\sin x$。
2. **作业 2 / 教材习题二 8（热传导方程 Duhamel 原理验证）**：若 $w(x,t;\tau)$ 满足 $w_t=a^2 w_{xx},\ w|_{t=\tau}=f(x,\tau)$，证明 $u(x,t)=\int_0^t w(x,t;\tau)\,\mathrm{d}\tau$ 满足 $u_t=a^2 u_{xx}+f(x,t),\ u|_{t=0}=0$。
   - **方法与证明**：显然 $u(x,0)=0$；由含参变上限积分求导得 $u_t=w(x,t;t)+\int_0^t w_t(x,t;\tau)\,\mathrm{d}\tau$，代入初值与方程即得 $u_t=f(x,t)+\int_0^t a^2 w_{xx}(x,t;\tau)\,\mathrm{d}\tau=f(x,t)+a^2 u_{xx}$。

</details>
```
