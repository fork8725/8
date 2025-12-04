# 一、标题页

学生姓名：［请填写姓名］

学生ID:［请填写ID］

课程名称：［请填写课程名称］

提交日期：［请填写提交日期］

# 二、引言

## 2.1业务场景

AeroNetB Aerospace 在商用飞机关键部件生产业务中，随着订单量年均30％的增长，生产环节暴露出新的管理痛点。一方面，核心部件（如机身承重结构、机翼传动组件）的生产流程涉及多车间协同，当前各车间数据仅在每日下班前汇总，导致生产进度跟踪滞后，异常情况（如零件加工精度不达标）发现时已造成2-3天工期延误；另一方面，客户对部件生产过程的透明化需求提升，部分高端客户要求实时查看订单部件的生产工序、质检节点及所用原材料溯源信息，现有数据体系无法满足实时数据共享需求。此外，原材料采购环节存在供应商交货周期波动问题，缺乏对供应商历史交货数据的分析能力，难以提前规避原材料短缺风险。

## 2.2设计目标

本次设计以“提升数据管理效率、保障数据安全、支撑业务决策”为核心目标，进一步细化实施标准：一是实现生产数据实时同步，各车间生产数据采集间隔缩短至15分钟内，生产异常响应时间控制在1小时内；二是构建客户专属数据共享通道，客户可通过加密端口查询订单部件的生产进度与质检报告，数据查询响应时间≤2秒；三是建立供应商评估数据模型，整合供应商交货周期、产品合格率等数据，自动生成供应商风险等级（高／中／低），辅助采购决策。

## 2.3设计方法

采用“业务流程拆解-数据链路重构-分层适配-动态优化”的设计方法，强化数据实时性与共享性：

1. 业务流程拆解：将生产流程按“原材料入库-粗加工-精加工-组装-质检-出库”拆解为6个核心环节，识别每个环节的数据采集点、数据交互需求及客户共享数据节点；

2. 数据链路重构：梳理各环节数据流向，建立生产数据、质检数据、供应商数据的跨车间、跨部门链路，明确数据同步频率与同步方式；

3. 分层适配设计：在概念建模阶段新增生产环节实体、供应商评估实体；逻辑建模阶段针对实时数据需求，优化数据库分区策略；物理建模阶段根据数据访问频率，调整存储介质；

4. 动态优化机制：建立数据同步监控指标、查询性能监控指标，当指标超出阈值时（如同步延迟＞15分钟），自动触发优化策略（如调整同步线程数）。

# 三、概念设计

## 3.1新增核心实体及属性定义

1. 生产环节记录（ProductionProcessRecord)：核心属性包括环节记录ID（唯一标识）、订单ID（关联生产订单）、部件ID（关联航空零件／组件）、环节名称（原材料入库／粗加工等）、负责车间ID、开始时间、结束时间、所用设备ID列表、操作人员ID、环节完成状态（待开始／进行中／已完成／异常终止）、异常原因（若有）、环节质检结果、环节耗时；

2. 客户数据共享权限（CustomerDataAccessRight)：核心属性包括权限ID（唯一标识）、客户ID（关联客户）、可访问订单ID列表、可访问数据类型（生产进度／质检报告／原材料溯源）、权限生效时间、权限失效时间、访问密码（加密存储）、访问日志ID、权限状态（启用／禁用）；

3. 供应商评估记录（SupplierEvaluationRecord)：核心属性包括评估ID（唯一标识）、供应商ID（关联供应商）、评估周期（月度／季度／年度）、评估开始时间、评估结束时间、交货周期平均值、交货周期波动值、产品合格率、服务响应速度（小时）、违约次数、评估得分（满分100）、风险等级（高／中／低）、评估人员ID、改进建议。

## 3.2新增实体关系说明

1. 生产订单与生产环节记录：一对多关系，一个生产订单对应多个生产环节记录（按生产流程顺序），通过订单ID关联，实现生产进度全程跟踪；

2. 客户与客户数据共享权限：一对多关系，一个客户可拥有多个数据共享权限（对应不同订单），一个权限仅归属一个客户，通过客户ID关联，精准控制客户数据访问范围；

3. 供应商与供应商评估记录：一对多关系，一个供应商对应多个评估记录（按评估周期），通过供应商ID关联，形成供应商长期评估档案；

4. 航空零件／组件与生产环节记录：一对一关系，一个部件的每个生产环节对应一条记录，通过部件ID关联，确保部件生产过程可追溯。

## 3.3ER图

# 四、逻辑设计

## 4.1数据库选型补充说明

在原有多数据库架构基础上，引入Redis数据库用于缓存高频访问数据（如客户查询的生产进度数据、供应商实时风险等级），将数据查询响应时间进一步缩短。各数据库分工调整：MS SQL Server 新增生产环节记录表、客户数据共享权限表、供应商评估记录表；MongoDB 新增生产异常处理文档集合、客户访问日志文档集合；InfluxDB新增生产设备运行状态时序数据模型；Redis缓存客户共享数据、供应商风险等级数据。

## 4.2关系型数据库逻辑模型补充（MS SQL Server）

**4.2.1生产环节记录表（ProductionProcessRecord）**

<table border="1" ><tr>
<td>字段名</td>
<td>数据类型</td>
<td>主键／外键</td>
<td>约束说明</td>
<td>备注</td>
</tr><tr>
<td>ProcessRec ordID</td>
<td>VARCHA<br>R(50)</td>
<td>主键</td>
<td>NOT NULL,<br>UNIQUE</td>
<td>环节<br>记录<br>唯一标<br>识，<br>格式<br>如<br>"PR-<br>20250<br>01"</td>
</tr><tr>
<td>OrderID</td>
<td>VARCHA<br>R(50)</td>
<td>外键（关联<br>ProductionOrder.OrderID)</td>
<td>NOT NULL</td>
<td>关联<br>生产<br>订单</td>
</tr><tr>
<td>PartID</td>
<td>VARCHA<br>R(50)</td>
<td>外键（关联<br>AviationPart.PartID/AircraftComponent.ComponentID)</td>
<td>NOT NULL</td>
<td>关联<br>生产<br>部件</td>
</tr><tr>
<td>ProcessNam e</td>
<td>VARCHA<br>R(50)</td>
<td>-</td>
<td>CHECK<br>(ProcessNa<br>meIN(＇原材料入库＇，粗<br>加工，精加<br>工＇，组装＇，<br>质检＇，出库<br>'))</td>
<td>生产<br>环节<br>名称</td>
</tr><tr>
<td>WorkshopID</td>
<td>VARCHA<br>R(50)</td>
<td>外键（关联<br>Workshop.WorkshopID)</td>
<td>NOT NULL</td>
<td>负责车间<br>ID</td>
</tr><tr>
<td>StartTime</td>
<td>DATETIM E</td>
<td>-</td>
<td>NOT NULL</td>
<td>环节<br>开始<br>时间</td>
</tr><tr>
<td>EndTime</td>
<td>DATETIM E</td>
<td>-</td>
<td>NULL</td>
<td>环节<br>结束<br>时<br>间，<br>未完<br>成时<br>为<br>NULL</td>
</tr><tr>
<td>EquipmentID S</td>
<td>VARCHA R(200)</td>
<td>-</td>
<td>NOT NULL</td>
<td>所用<br>设备<br>ID 列表，<br>用逗<br>号分<br>隔</td>
</tr><tr>
<td>OperatorID</td>
<td>VARCHA<br>R(50)</td>
<td>外键（关联<br>Employee.EmployeeID)</td>
<td>NOT NULL</td>
<td>操作人员<br>ID</td>
</tr><tr>
<td>ProcessStat us</td>
<td>VARCHA R(20)</td>
<td>-</td>
<td>CHECK<br>(ProcessStat us IN(＇待开始＇，进行中<br>已完成＇，<br>异常终止＇)）</td>
<td>环节<br>完成状态</td>
</tr><tr>
<td>AbnormalRe ason</td>
<td>TEXT</td>
<td>-</td>
<td>NULL</td>
<td>异常原<br>因，<br>仅异常终<br>止时填写</td>
</tr><tr>
<td>QualityChec kResult</td>
<td>VARCHA<br>R(20)</td>
<td>-</td>
<td>CHECK<br>(QualityChec kResult IN (' 合格＇，不合<br>格＇，待检测'))</td>
<td>环节<br>质检结果</td>
</tr><tr>
<td>ProcessDura tion</td>
<td>INT</td>
<td>-</td>
<td>NULL</td>
<td>环节<br>耗时（分<br>钟）<br>，结束后计算</td>
</tr></table>

### 4.2.2新增关联表

1. 生产设备关联表（ProductionEquipmentRelation)：记录生产环节与设备的详细关联，字段包括关联ID（主键）、环节记录ID（外键）、设备ID（外键）、设备使用时长（分钟）、设备运行状态（正常／异常）、设备维护需求（有／无）；

2. 原材料溯源关联表（RawMaterialTraceRelation)：关联部件与所用原材料，字段包括关联ID（主键）、部件ID（外键）、原材料ID（外键）、原材料用量、原材料批次号、供应商ID（外键）、入库时间。

## 4.3文档型数据库逻辑模型补充（MongoDB）

### 4.3.1 生产异常处理文档集合（ProductionAbnormalHandling）

**{**

＂id": "AH-2025001",/／异常处理ID

＂ProcessRecordID": "PR-2025001",/／关联生产环节记录ID

＂AbnormalType":＂设备故障”，/／异常类型（设备故障／人员操作失误／原材料问题）

＂AbnormalDescription":＂精加工设备X-2025主轴转速异常，导致零件表面精度不达标＂,/／异常详细描述

＂AbnormalTime": "2025-11-26 10:30:00",/／异常发现时间

＂HandlerID": "EMP-2025010",/／处理人员ID

＂HandlingProcess":[/／处理流程子文档

{

"Step":1,

＂Action":＂停机检查设备＂，

"ActionTime": "2025-11-26 10:35:00",

＂Result":＂确认主轴轴承磨损”

},

{

"Step":2,

＂Action":＂更换主轴轴承”，

"ActionTime": "2025-11-26 12:10:00",

＂Result":＂设备恢复正常转速＂

},

{

"Step":3,

＂Action":＂重新加工零件”，

"ActionTime": "2025-11-26 13:00:00",

＂Result":＂零件精度达标”

}

],

＂HandlingResult":＂已解决”，/／处理结果（已解决／待解决／无法解决）

＂LossAssessment":{/／损失评估子文档

＂TimeLoss":150,/／时间损失（分钟）

＂MaterialLoss":2,/／材料损失（件）

＂EconomicLoss":5000/／经济损失（元）

},

＂PreventiveMeasures":＂每周检查设备主轴轴承磨损情况，提前更换易损件＂,/／预防措施

＂UpdateTime": "2025-11-26 14:00:00"/／最后更新时间

｝了

## 4.4时序数据库逻辑模型补充（InfluxDB）

**4.4.1生产设备运行状态数据表（ProductionEquipmentStatus）**

<table border="1" ><tr>
<td>组成部分</td>
<td>字段名称</td>
<td>数据类型</td>
<td>说明</td>
</tr><tr>
<td>Measurement</td>
<td>ProductionEquipmentStatus</td>
<td>-</td>
<td>测量值名称，代表生产设备运行状态数据集合</td>
</tr><tr>
<td>Tag （索引字段）</td>
<td>EquipmentID</td>
<td>字符串</td>
<td>设备唯一标识，用于按设备过滤查询</td>
</tr><tr>
<td>Tag （索引字段）</td>
<td>WorkshopID</td>
<td>字符串</td>
<td>所属车间ID ，用于按车间聚合查询</td>
</tr><tr>
<td>Tag （索引字段）</td>
<td>EquipmentType</td>
<td>字符串</td>
<td>设备类型（如数控机床／组装机器<br>人）</td>
</tr><tr>
<td>Field（值字段）</td>
<td>RunningStatus</td>
<td>字符串</td>
<td>运行状态（正常运行／待机／故障／<br>维护中）</td>
</tr><tr>
<td>Field（值字段）</td>
<td>RotationalSpeed</td>
<td>浮点数</td>
<td>转速（转／分<br>钟），仅旋转设备记录</td>
</tr><tr>
<td>Field（值字段）</td>
<td>Temperature</td>
<td>浮点数</td>
<td>设备温度（℃）</td>
</tr><tr>
<td>Field（值字段）</td>
<td>VibrationAmplitude</td>
<td>浮点数</td>
<td>振动幅度<br>(mm/s)</td>
</tr><tr>
<td>Field（值字段）</td>
<td>PowerConsumption</td>
<td>浮点数</td>
<td>耗电量（kW·h）</td>
</tr><tr>
<td>Timestamp</td>
<td>Time</td>
<td>时间戳</td>
<td>数据采集时间，精确到秒</td>
</tr></table>

## 4.5缓存数据库模型（Redis）

**4.5.1客户共享数据缓存（CustomerSharedDataCache）**

<table border="1" ><tr>
<td>缓存键（Key）</td>
<td>缓存值<br>（Value）类型</td>
<td>缓存内容说明</td>
<td>过期时间</td>
</tr><tr>
<td>Customer:{CustomerID}:Order:{OrderID}</td>
<td>Hash</td>
<td>存储对应客户订单的生产进度（各环节完成状态、预计完成时间）、<br>质检报告摘要</td>
<td>24 小时</td>
</tr><tr>
<td>Customer:{CustomerID}:AccessLog</td>
<td>List</td>
<td>存储客户最近10 次数据访<br>问记录（访问时间、访问数据类型、IP 地址）</td>
<td>7 天</td>
</tr><tr>
<td>Supplier:{SupplierID}:RiskLevel</td>
<td>String</td>
<td>存储供应商当前风险等级<br>（高／中／<br>低）、最新评估得分</td>
<td>12 小时</td>
</tr></table>

# 五、安全设计与访问控制优化

## 5.1基于角色的访问控制（RBAC）优化

新增两大角色，完善生产与供应商管理权限体系：

**5.1.2新增角色及权限范围**

<table border="1" ><tr>
<td>角色ID</td>
<td>角色名称</td>
<td>对应岗位</td>
<td>数据访问权<br>限</td>
<td>操作执行权<br>限</td>
<td>审批权限</td>
</tr><tr>
<td>R-008</td>
<td>生产主管</td>
<td>生产部门负责人</td>
<td>全车间生产<br>数据、设备<br>运行数据、<br>异常处理数<br>据</td>
<td>生产计划调<br>整、异常处<br>理指派、设<br>备维护安排</td>
<td>生产延期审<br>批、异常损<br>失评估审批</td>
</tr><tr>
<td>R-009</td>
<td>采购专员</td>
<td>采购部门专员</td>
<td>供应商评估<br>数据、原材<br>料库存数<br>据、采购订<br>单数据</td>
<td>采购订单创<br>建、供应商<br>信息更新、<br>原材料入库<br>确认</td>
<td>供应商风险<br>预警处理审<br>批、采购金<br>额审批</td>
</tr></table>

### 5.1.2权限实现机制优化

引入“数据访问范围动态调整”功能，例如生产主管仅在工作时间（8:00-18:00）拥有全车间数据访问权限，非工作时间仅能访问异常数据；针对客户共享数据，采用“一次性访问令牌”机

制，客户每次访问需通过邮箱／手机验证获取临时令牌，令牌有效期30分钟，提升数据共享安全性。

## 5.2数据安全保障措施强化

1. 生产数据脱敏：对生产环节记录中的设备ID、操作人员ID进行部分脱敏（如显示前3位＋****)，仅拥有生产主管权限的角色可查看完整信息；

2. 实时数据加密传输：各车间生产数据通过MQTT协议传输时，采用TLS 1.3加密，防止数据传输过程中被窃取或篡改；

3. 客户数据访问审计：建立客户数据访问审计机制，审计内容包括访问时间、访问IP、访问数据、操作行为（查看／下载），审计日志保存至MongoDB，保存期限3年；

4. 供应商数据备份：对供应商评估记录采用“本地＋异地”双备份策略，本地备份每日执行，异地备份每周执行，防止数据丢失。

# 六、数据集成与实时处理优化

## 6.1多类型数据集成方案补充

1. 数据接入层新增：生产设备通过传感器实时采集运行数据，经边缘计算网关预处理后接入InfluxDB；客户数据共享请求通过API网关接入，验证权限后从Redis缓存或源数据库获取数据；

2. 数据转换层优化：新增生产数据格式校验规则，确保各车间上传的生产环节数据字段统一、格式正确；对供应商评估数据进行标准化处理（如将不同格式的日期统一为“YYYY-MM-DD");

3. 数据服务层新增：针对生产管理提供“生产进度实时监控API”“设备异常预警API”，针对采购管理提供“供应商风险查询API”“原材料库存预警API”。

## 6.2物联网实时数据处理设计拓展

在InfluxDB中新增“设备故障预测”功能，基于设备历史运行数据（温度、振动幅度、转速等），通过机器学习算法（如LSTM）建立故障预测模型，当预测设备未来24小时内故障概率＞70％时，自动向生产主管发送设备维护提醒，并推送最优维护时间窗口（避开生产高峰期），减少设备故障对生产进度的影响。同时，将设备故障预测结果同步至Redis缓存，供生产管理人员实时查看。

