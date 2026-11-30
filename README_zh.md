# FLAC3D 7.0 — CAES 第4.2节建模工程 v1

## 重要状态
这是依据《结构.pdf》第2章、第3章、第4.1节及此前讨论形成的**待实机验证的工程代码**。已在普通 Python 环境运行网格生成器、核对网格分组和局部右手方向；没有 FLAC3D 许可证/执行环境，未实际求解，不能保证所有 FISH/命令在每个7.0补丁版本中直接执行。无计算云图或安全结论。不要把任意已保存状态视为安全状态。第4.2节应待验证通过后撰写结果。

## 如何运行
1. 将压缩包全部解压到英文路径，例如 D:\FLAC_CAES_v1。FLAC3D 7.0 的当前工作目录切换到该文件夹（在控制台输入 `program directory 'D:/FLAC_CAES_v1'`，或通过软件界面设置当前目录）。
2. 控制台逐条运行下面的 `program call` 命令。每一阶段查看控制台的收敛信息，若发生错误或超过最大步数而未收敛，停止，不要继续调用下一阶段。
3. `model restore '存档名'` 可恢复各阶段。模型图在 Plot 中添加 Zone、Structure、Gridpoint 等项；查看 Zone Group、Displacement、Stress、State、Temperature。
4. `.dat`、`.fis` 均可用文本编辑器修改；除重新生成网格外，不依赖外部 Python。网格已经包含。改变几何后必须用 `python make_mesh.py` 重新生成网格和标签，并从01开始计算；钢衬厚度也应同步修改 00_parameters.fis 的 ds。

|顺序|控制台命令|预期存档/检查|
|---|---|---|
|1|`program call '01_mesh.dat'`|01_mesh，完整围岩、预留开挖和衬砌分组；8064 Zones / 12099 gridpoints（默认）|
|2|`program call '02_stress_excavation.dat'`|02_insitu、02_excavated；初始应力约-2.806 MPa，查看屈服和收敛|
|3|`program call '03_lining.dat'`|03_concrete、03_lined、03_pressure_check；100 kPa 净压力下右侧洞壁位移应向外，界面应传递压应力|
|4a|`program call '04_elastic_verification.dat'`|04_elastic_check；均质弹性无限域解析解参考 u=0.000666667 m（有限域有误差）|
|4b|`program call '04b_steel_temperature_check.dat'`|04b_steel_temperature_check；独立钢衬+20 K，双向约束理论应力 -72 MPa，膜力 -1.44 MN/m；后续10步不应继续增加|
|4c|`program call '04c_attached_temperature_check.dat'`|04c_steel_only、04c_host_only；验证宿主温度插值、重复加载风险|
|3b|`program call '03b_initial_pressure.dat'`|03_operation_initial；逐级施加12 MPa绝对压力；若未收敛不保存成功存档|
|5a|`program call '05_thermal_init.dat'`|05_thermal_ready；192个热流边界面|
|5b|`program call '05_run_demo.dat'`|05_demo_result；120 s调试路径，非真实AA-CAES运行路径|

3b必须在确认压力方向、界面受力、混凝土和钢衬安全、围岩初始状态之后运行。若已有同名旧存档，先移走，以免误读旧结果。05_demo_result可能是提前停止状态，必须检查 run_ok=1 与 t_run=120 s。`00_run_mechanical.dat`仅为便利入口，首次建议逐文件运行，不自动串联高压和热力阶段。

## 参数与假设
- G2: E=15 GPa, nu=0.25, c=1.1 MPa, friction=40°, tension=0.5 MPa, dilation=5°, rho=2600 kg/m³。G1 E=30 GPa, nu=.22, c=2 MPa, friction=50°, tension=1 MPa, dilation=10°；G3 E=5 GPa, nu=.30, c=.5 MPa, friction=30°, tension=.1 MPa, dilation=0°。按此前建议统一密度。
- 坐标 X横向、Y洞轴、Z竖直；自由地表z=0、洞中心(0,0.5,-110)，宽160、高190、轴向1m。外侧X法向固定、底面Z法向固定、Y方向所有实体节点固定。Liner采用局部轴向固定、旋转约束近似平面应变。边界和轴向层数需独立性验证。固定侧边不是原位应力边界，须检查平衡后应力比。
- 开挖半径8m、钢衬气侧半径7.50m、混凝土内表面7.52m；Liner置于混凝土内表面(7.52m)，近似代替钢衬中面7.51m，未建20mm钢实体。热流按数值内壁面积计算，未严格校正气侧、中面面积的微小差异（约0.27%）。
- 围岩采用不配置软化表的 strain-softening 模型；应比较标准MC结果验证强度恒定。混凝土、钢衬线弹性，超限只能判定不可行或待验证，不能模拟开裂、屈曲及疲劳。
- 界面刚度3.6e12 Pa/m为初始假设，按混凝土刚度与0.12m径向网格约10倍量级估计；建议测试0.5、1、2倍。无黏聚和抗拉，摩擦角30°；小变形下不模拟大范围接触搜索。钢衬局部坐标使用径向法向近似。
- pext=101325 Pa为无独立外水压、初始参考大气压的模型约定；绝压12 MPa对应净压11.898675 MPa。压力只施加在钢衬，FLAC Liner的正压力沿局部z（指向洞内），因此用负净压。必须实机检查方向，不能将接触反力再次扣除。
- G2各数值、热物性、材料等级按手稿表2-3；几何基准域、界面刚度、求解精度及调试工况为新增数值假设，不是工程实测。

## 热力模块
钢衬每个混凝土内表面面片保存一个 Ts。采用上一时刻混凝土面平均温度冻结、空气温度分段常值的指数积分，计算钢衬新温度及时间平均 q_as、q_sc。每个步长把 q_sc 施加于混凝土，q_as作为空气能量方程交换量。不是之前建议的完全隐式界面迭代；必须做 dt=10、5、2.5、1 s 对比（保持总时长不变），若结果不独立，需要缩短步长或迭代耦合。钢衬能量残差只是钢衬ODE的代数残差，不能代替全域热平衡。FISH 输出单位为当前薄层 W，转系统级须乘 Leq/slice_length（或按实际换热面积换算）。

FLAC3D 7.0结构节点温度增量默认由宿主插值。此程序尝试在热传导步将钢衬热膨胀系数置零，力学步恢复并写入自定义 dTs；其有效性和是否重复加载尚未实机验证。04b/04c必须先通过，且还需在真实附着热传导步中对比同样的时序。若失败，将 steel_thermal=0 并重新从01运行（或在05阶段恢复后修改变量），仅用于隔离热流与围岩热应力调试，不能作为完整论文热力模型。

`05_thermal.fis` 的 run_demo 中压力和温度是短时线性调试路径（12→12.1 MPa, 288.15→303.15 K），不是第三章计算结果。后续以第三章真实绝对压力、空气温度时间序列替换，并保持物理时间步与实际轨迹一致。热输出通过控制台以及FISH history获取；history按求解步采样可能重复，最终分析以实际物理时间为索引。

## 验证与后续工作
- 04a是独立弹性近似验证，有限矩形边界与无限域解析解有差别；网格加密、边界扩展后应收敛。默认径向网格近洞较细、远场逐渐放大，轴向仅两层，不是已验证网格。
- 04b/04c是钢衬温度接口诊断；需要比较实际膜力、应力及多步加载结果。还需显式钢衬传热模型对比、热流能量平衡、施工步长、界面刚度、荷载步长和几何独立性分析。
- 未完成第2.2节的全路径屈服事件、塑性历史、强度折减、钢衬屈曲和综合 I_geo 自动判定；这些不在本次五阶段范围内，不能据此声明任何压力安全。
- 参考：FLAC3D 7.0 官方 zone import、zone initialize-stresses、structure liner create/apply/property/recover、zone face apply、struct.node.temp.increment、thermal input 等文档。
