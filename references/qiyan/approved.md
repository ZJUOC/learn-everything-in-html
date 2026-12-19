### 27.3 方差估计：无偏与误差小是两件事 {#loss .transfer-core}

::: {.zone .given}

仍取 $A=X_1^2+X_2^2$。后两空用 $T=A/4$ 估计 $\sigma^2$。它无偏吗？均方误差是多少？

:::

::: {.zone}

由 $E(X_i)=0$ 得 $E(X_i^2)=D(X_i)=\sigma^2$，所以 $E(A)=2\sigma^2$。

$$E(A/2)=\sigma^2,\qquad E(A/4)=\sigma^2/2.$$

:::

::: {.zone .law}

定义 · 无偏性

$T$ 估计 $\theta$ 时，**无偏性**要求对每个可能的 $\theta$ 都有 $E_\theta(T)=\theta$。两者之差 $E_\theta(T)-\theta$ 称为偏差。

:::

::: {.zone .answer}

这里 $\theta=\sigma^2$。$A/2$ 无偏，$A/4$ 有偏，偏差为 $-\sigma^2/2$。

:::

#### 均方误差：方差的减少能抵消偏差的平方吗？ {#risk}

偏差是误差的平均值，高估和低估可以抵消。若先把每次的误差平方，再取平均呢？

::: {.zone .law}

定义 · 均方误差（MSE）

以 $\sigma^2$ 为目标，**均方误差**可分成两项：

$$\begin{aligned}
\operatorname{MSE}(T)&=E[(T-\sigma^2)^2]\\
&=D(T)+[E(T)-\sigma^2]^2.
\end{aligned}$$

$D(T)$ 是方差，$E(T)-\sigma^2$ 是偏差。

:::

<details><summary>展开平方，交叉项为何消失</summary>

把误差写成 $(T-E(T))+(E(T)-\sigma^2)$。第二项是常数，第一项的期望为零，所以两项乘积的期望也为零。剩下两个平方项分别给出方差和偏差的平方。

</details>

::: {.zone}

第一空得 $A/\sigma^2\sim\chi^2(2)$。卡方量的方差是自由度的两倍，故 $D(A)=4\sigma^4$。对无偏的 $A/2$，均方误差就等于 $D(A)/4=\sigma^4$。

<details class="reason" open><summary>把方差和偏差代入</summary>

$$\begin{aligned}
D(A/4)&=\frac{D(A)}{4^2}=\frac{\sigma^4}{4},\\
\operatorname{MSE}(A/4)&=\frac{\sigma^4}{4}+\left(-\frac{\sigma^2}{2}\right)^2\\
&=\frac{\sigma^4}{2}.
\end{aligned}$$

</details>

:::

::: {.zone .answer}

$A/4$ **有偏**，但它的均方误差为 $\sigma^4/2$，只有无偏估计 $A/2$ 的一半。

:::


<details><summary>卡方量的期望和方差</summary>

标准正态 $Z$ 满足 $E(Z^2)=1$。其密度 $\varphi$ 满足 $\varphi'(z)=-z\varphi(z)$，分部积分得

$$E(Z^4)=-\int_{-\infty}^{\infty}z^3\varphi'(z)\,dz=3E(Z^2)=3.$$

边界项 $z^3\varphi(z)$ 在两端都趋于零。因此 $D(Z^2)=3-1=2$。$k$ 个独立平方相加，期望为 $k$，方差为 $2k$。

</details>

#### MSE 更小，就能说“更有效”吗？ {#efficiency}

::: {.zone .law}

定义 · 有效性

本课只在同一参数的两个无偏估计量之间比较**有效性**。若对所有 $\theta$ 都有

$$D_\theta(T_1)\le D_\theta(T_2),$$

且至少对一个 $\theta$ 严格小于，就称 $T_1$ 比 $T_2$ 更有效。

:::

若两者都无偏，比较 MSE 就是比较方差。这里 $A/4$ 的 **MSE 更小**，但它有偏，不能说它比 $A/2$ 更有效。

