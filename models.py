from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, DECIMAL, CheckConstraint, ForeignKey
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")

# 4.2.1 生产环节记录表（ProductionProcessRecord）
class ProductionProcessRecord(Base):
    __tablename__ = "productionprocessrecord"
    processrecordid = Column(String(50), primary_key=True, nullable=False, unique=True)
    orderid = Column(String(50), nullable=False)
    partid = Column(String(50), nullable=False)
    processname = Column(String(50), nullable=False)
    workshopid = Column(String(50), nullable=False)
    starttime = Column(TIMESTAMP, nullable=False)
    endtime = Column(TIMESTAMP, nullable=True)
    equipmentids = Column(String(200), nullable=False)  # comma-separated IDs
    operatorid = Column(String(50), nullable=False)
    processstatus = Column(String(20), nullable=False, default='待开始')
    abnormalreason = Column(Text, nullable=True)
    qualitycheckresult = Column(String(20), nullable=False, default='待检测')
    processduration = Column(Integer, nullable=True)

    __table_args__ = (
        CheckConstraint("processname IN ('原材料入库','粗加工','精加工','组装','质检','出库')", name="chk_processname"),
        CheckConstraint("processstatus IN ('待开始','进行中','已完成','异常终止')", name="chk_processstatus"),
        CheckConstraint("qualitycheckresult IN ('合格','不合格','待检测')", name="chk_qualitycheckresult"),
    )

# 4.2.2 新增关联表 1：生产设备关联表（ProductionEquipmentRelation）
class ProductionEquipmentRelation(Base):
    __tablename__ = "productionequipmentrelation"
    relationid = Column(String(50), primary_key=True, nullable=False, unique=True)
    processrecordid = Column(String(50), ForeignKey("productionprocessrecord.processrecordid"), nullable=False)
    equipmentid = Column(String(50), nullable=False)
    usageduration_minutes = Column(Integer, nullable=False)
    runningstatus = Column(String(10), nullable=False, default='正常')
    maintenanceneeded = Column(String(5), nullable=False, default='无')

    __table_args__ = (
        CheckConstraint("runningstatus IN ('正常','异常')", name="chk_runningstatus"),
        CheckConstraint("maintenanceneeded IN ('有','无')", name="chk_maintenanceneeded"),
    )

# 4.2.2 新增关联表 2：原材料溯源关联表（RawMaterialTraceRelation）
class RawMaterialTraceRelationAssoc(Base):
    __tablename__ = "rawmaterialtracerelation"
    relationid = Column(String(50), primary_key=True, nullable=False, unique=True)
    partid = Column(String(50), nullable=False)
    rawmaterialid = Column(String(50), nullable=False)
    rawmaterialusage = Column(DECIMAL(10, 2), nullable=False)
    materialbatchno = Column(String(50), nullable=False)
    supplierid = Column(String(50), nullable=False)
    inboundtime = Column(TIMESTAMP, nullable=False)
