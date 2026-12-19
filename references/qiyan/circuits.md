### 1.1 换路后电容从哪个电压开始 {#rc .transfer-core}

:::: {.block .example .walk}
**例 1 · 【编者变式】带初值的充电**

::: {.zone .given}

电容下端接地，上端电压原为 $2\,\mathrm V$。在 $t=0$ 经 $2\,\mathrm{k\Omega}$ 电阻接至恒定 $6\,\mathrm V$，$C=5\,\mu\mathrm F$。多久到 $4\,\mathrm V$？

:::

::: {.zone}

电阻两端最多只有有限电压，电流有限，瞬间送不进有限电荷，故 $u(0^+)=2\,\mathrm V$。取流入电容上端为正，

$$C\frac{du}{dt}=\frac{6\,\mathrm V-u}{R}.$$

右边不是 $u$ 的常数倍，却正比于离终值还差的电压。记这个差为 $w=6\,\mathrm V-u$，则 $w'=-w/(RC)$，所以 $w(t)=4\,\mathrm V\,e^{-t/(RC)}$。

:::
::::

::: {.zone .law}

定义 · 时间常数

稳定一阶电路中，偏离终值的量衰减为初值的 $1/e$ 所需时间称为 **时间常数**。这里 $\tau=RC=10\,\mathrm{ms}$，因为 $\Omega\cdot\mathrm F=\mathrm s$。

:::

::: {.zone .answer}

到 $4\,\mathrm V$ 时还差 $2\,\mathrm V$，故 $e^{-t/\tau}=1/2$，$t=10\ln 2\,\mathrm{ms}$。电压从 2 伏单调趋向 6 伏，解唯一。

:::

#### 负载改变了终值 {#load}

只在换路同时给电容并联另一个 $2\,\mathrm{k\Omega}$ 电阻。原式右端漏掉了分流 $u/R$，应改成 $(6\,\mathrm V-2u)/R$。令导数为零得终值 $3\,\mathrm V$，偏差按 $RC/2$ 衰减，$u=(3-e^{-2t/(RC)})\,\mathrm V$。因此永远到不了 4 伏，不能只换时间常数。
