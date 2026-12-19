"""工单问题记录服务 - 记录提交/审批环节中出现的各类问题"""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.work_order_issue_log import WorkOrderIssueLog
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

# 问题类型常量
class IssueType:
    PERMISSION = 'permission'         # 权限不足(403)
    NOT_FOUND = 'not_found'           # 工单不存在(404)
    STATUS_ERROR = 'status_error'     # 状态不符(400)
    VALIDATION = 'validation'         # 数据校验失败(400)
    SYSTEM_ERROR = 'system_error'     # 系统异常(500)


# 操作环节常量
class OperationStage:
    SUBMIT = 'submit'
    RECALL = 'recall'
    APPROVE = 'approve'


class IssueLogService:
    """工单问题记录服务"""

    def __init__(self, db: Session):
        self._db = db

    def log_issue(
        self,
        work_order_type: str,
        operator_name: str,
        operator_id: int | None,
        operator_role: str | None,
        operation_stage: str,
        issue_type: str,
        error_code: int | None = None,
        error_message: str | None = None,
        work_order_id: int | None = None,
        work_order_no: str | None = None,
        request_params: str | None = None
    ) -> None:
        """记录工单问题到数据库"""
        try:
            issue_log = WorkOrderIssueLog(
                work_order_type=work_order_type,
                work_order_id=work_order_id,
                work_order_no=work_order_no,
                operator_name=operator_name,
                operator_id=operator_id,
                operator_role=operator_role,
                operation_stage=operation_stage,
                issue_type=issue_type,
                error_code=error_code,
                error_message=error_message,
                request_params=request_params
            )
            self._db.add(issue_log)
            self._db.commit()
            logger.info(
                f"[问题记录] 已入库: type={work_order_type}, stage={operation_stage}, "
                f"issue={issue_type}, code={error_code}, operator={operator_name}, "
                f"work_order_no={work_order_no}, msg={error_message}"
            )
        except Exception as e:
            logger.error(f"[问题记录] 入库失败: {str(e)}", exc_info=True)
            self._db.rollback()

    def log_from_exception(
        self,
        work_order_type: str,
        operator_name: str,
        operator_id: int | None,
        operator_role: str | None,
        operation_stage: str,
        exc: Exception,
        work_order_id: int | None = None,
        work_order_no: str | None = None,
        request_params: str | None = None
    ) -> None:
        """从异常对象中提取信息并记录问题"""
        if isinstance(exc, HTTPException):
            status_code = exc.status_code
            detail = str(exc.detail)

            if status_code == 403:
                issue_type = IssueType.PERMISSION
            elif status_code == 404:
                issue_type = IssueType.NOT_FOUND
            elif status_code == 400:
                if '状态' in detail or '只有' in detail:
                    issue_type = IssueType.STATUS_ERROR
                else:
                    issue_type = IssueType.VALIDATION
            else:
                issue_type = IssueType.SYSTEM_ERROR
        else:
            status_code = 500
            detail = str(exc)
            issue_type = IssueType.SYSTEM_ERROR

        self.log_issue(
            work_order_type=work_order_type,
            operator_name=operator_name,
            operator_id=operator_id,
            operator_role=operator_role,
            operation_stage=operation_stage,
            issue_type=issue_type,
            error_code=status_code,
            error_message=detail,
            work_order_id=work_order_id,
            work_order_no=work_order_no,
            request_params=request_params
        )
