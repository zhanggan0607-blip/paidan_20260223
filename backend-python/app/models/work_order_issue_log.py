from sqlalchemy import BigInteger, Boolean, Column, DateTime, Index, Integer, String, Text
from sqlalchemy.sql import func

from app.database import Base
from app.models.mixins import SerializationMixin


class WorkOrderIssueLog(Base, SerializationMixin):
    """工单问题记录表 - 记录提交/审批环节中出现的各类问题"""
    __tablename__ = "work_order_issue_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    work_order_type = Column(String(50), nullable=False, comment="工单类型: periodic_inspection/temporary_repair/spot_work")
    work_order_id = Column(BigInteger, nullable=True, comment="工单ID")
    work_order_no = Column(String(50), nullable=True, comment="工单编号")
    operator_name = Column(String(100), nullable=False, comment="操作人员姓名")
    operator_id = Column(BigInteger, nullable=True, comment="操作人员ID")
    operator_role = Column(String(50), nullable=True, comment="操作人员角色")
    operation_stage = Column(String(20), nullable=False, comment="发生环节: submit/recall/approve")
    issue_type = Column(String(50), nullable=False, comment="问题类型: permission/not_found/status_error/validation/system_error")
    error_code = Column(Integer, nullable=True, comment="HTTP状态码: 400/403/404/500")
    error_message = Column(Text, nullable=True, comment="错误详情")
    request_params = Column(Text, nullable=True, comment="请求参数(脱敏)")
    created_at = Column(DateTime, server_default=func.now(), nullable=False, comment="问题发生时间")
    resolved = Column(Boolean, default=False, nullable=False, comment="是否已解决")
    resolved_at = Column(DateTime, nullable=True, comment="解决时间")
    resolve_remark = Column(Text, nullable=True, comment="解决说明")

    __table_args__ = (
        Index('idx_issue_log_type_id', 'work_order_type', 'work_order_id'),
        Index('idx_issue_log_operator', 'operator_name'),
        Index('idx_issue_log_stage_type', 'operation_stage', 'issue_type'),
        Index('idx_issue_log_created_at', 'created_at'),
        Index('idx_issue_log_resolved', 'resolved'),
        {'comment': '工单问题记录表'}
    )
