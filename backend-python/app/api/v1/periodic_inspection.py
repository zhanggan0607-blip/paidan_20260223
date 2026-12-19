"""
定期巡检API
提供定期巡检工单的HTTP接口
"""
from app.utils.logging_config import get_logger

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import UserInfo, check_data_access, get_current_user_required, get_manager_user
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.periodic_inspection import (
    PeriodicInspectionApprove,
    PeriodicInspectionCreate,
    PeriodicInspectionPartialUpdate,
    PeriodicInspectionUpdate,
)
from app.services.periodic_inspection import PeriodicInspectionService
from app.services.issue_log_service import IssueLogService, OperationStage

logger = get_logger(__name__)
router = APIRouter(prefix="/periodic-inspection", tags=["Periodic Inspection Management"])


@router.get("/all/list", response_model=ApiResponse)
def get_all_periodic_inspection(
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_current_user_required)
):
    """
    获取所有定期巡检（不分页）
    普通用户只能看到自己的数据，管理员可以看到所有数据
    """
    service = PeriodicInspectionService(db)
    items = service.get_all_unpaginated()

    if not user_info.is_manager and user_info.name:
        items = [item for item in items if item.maintenance_personnel == user_info.name]

    if not items:
        return ApiResponse.success([])

    counts_map = service.get_inspection_counts_batch(items)

    result = []
    for item in items:
        item_dict = item.to_list_dict()
        counts = counts_map.get(item.inspection_id, {'total_count': 0, 'filled_count': 0})
        item_dict['total_count'] = counts['total_count']
        item_dict['filled_count'] = counts['filled_count']
        result.append(item_dict)

    return ApiResponse.success(result)


@router.get("", response_model=PaginatedResponse)
def get_periodic_inspection_list(
    page: int = Query(0, ge=0, description="Page number, starts from 0"),
    size: int = Query(10, ge=1, le=1000, description="Page size"),
    project_name: str | None = Query(None, description="Project name (fuzzy search)"),
    client_name: str | None = Query(None, description="Client name (fuzzy search)"),
    inspection_id: str | None = Query(None, description="Inspection ID (fuzzy search)"),
    status: str | None = Query(None, description="Status"),
    statuses: str | None = Query(None, description="Multiple statuses (comma-separated)"),
    year: int | None = Query(None, description="Year filter for plan_start_date"),
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_current_user_required)
):
    """
    分页获取定期巡检列表
    普通用户只能看到自己的数据，管理员可以看到所有数据
    """
    service = PeriodicInspectionService(db)
    maintenance_personnel = user_info.get_maintenance_personnel_filter()

    logger.info(f"[PC端定期巡检] user={user_info.name}, is_manager={user_info.is_manager}, filter={maintenance_personnel}")

    status_list = None
    if statuses:
        status_list = [s.strip() for s in statuses.split(',') if s.strip()]

    items, total = service.get_all(
        page, size, project_name, client_name, inspection_id, status, maintenance_personnel,
        statuses=status_list, year=year
    )

    if not items:
        return PaginatedResponse.success([], total, page, size)

    counts_map = service.get_inspection_counts_batch(items)

    result = []
    for item in items:
        item_dict = item.to_list_dict()
        counts = counts_map.get(item.inspection_id, {'total_count': 0, 'filled_count': 0})
        item_dict['total_count'] = counts['total_count']
        item_dict['filled_count'] = counts['filled_count']
        result.append(item_dict)

    return PaginatedResponse.success(result, total, page, size)


@router.get("/{id}", response_model=ApiResponse)
def get_periodic_inspection_by_id(
    id: int,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_current_user_required)
):
    """
    根据ID获取定期巡检详情
    管理员可查看所有工单，运维人员只能查看自己的工单
    """
    service = PeriodicInspectionService(db)
    inspection = service.get_by_id(id)

    logger.info(f"[定期巡检详情] id={id}, user={user_info.name}, role={user_info.role}, is_manager={user_info.is_manager}, maintenance_personnel={inspection.maintenance_personnel}")

    if not check_data_access(user_info, inspection.maintenance_personnel):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权查看此工单"
        )

    return ApiResponse.success(inspection.to_dict())


@router.post("", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
def create_periodic_inspection(
    dto: PeriodicInspectionCreate,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_manager_user)
):
    """
    创建定期巡检
    需要管理员或部门经理权限
    """
    service = PeriodicInspectionService(db)
    inspection = service.create(dto, user_info.id, user_info.name)
    return ApiResponse.success(inspection.to_dict(), "Created successfully")


@router.put("/{id}", response_model=ApiResponse)
def update_periodic_inspection(
    id: int,
    dto: PeriodicInspectionUpdate,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_manager_user)
):
    """
    更新定期巡检
    需要管理员或部门经理权限
    """
    service = PeriodicInspectionService(db)
    inspection = service.update(id, dto, user_info.id, user_info.name)
    return ApiResponse.success(inspection.to_dict(), "Updated successfully")


@router.patch("/{id}", response_model=ApiResponse)
def partial_update_periodic_inspection(
    id: int,
    dto: PeriodicInspectionPartialUpdate,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_current_user_required)
):
    """
    部分更新定期巡检
    管理员可更新所有工单，运维人员只能更新自己的工单

    填写内容不需要管理员权限，但状态审批需要管理员权限
    """
    service = PeriodicInspectionService(db)
    existing = service.get_by_id(id)

    if not check_data_access(user_info, existing.maintenance_personnel):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权修改此工单"
        )

    if dto.status in ['已完成', '已退回'] and not user_info.is_manager:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="工单审批需要管理员或部门经理权限"
        )

    if dto.status == '待确认' and existing.status == '执行中':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请使用提交接口(/submit)提交工单，不能通过更新接口直接修改状态"
        )

    if dto.status == '待确认' and existing.status == '已退回':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请使用提交接口(/submit)重新提交工单，不能通过更新接口直接修改状态"
        )

    if dto.status == '已退回':
        from app.utils.work_order_utils import validate_reject_reason
        validate_reject_reason(dto.reject_reason)

    inspection = service.partial_update(id, dto, user_info.id, user_info.name)
    return ApiResponse.success(inspection.to_dict(), "更新成功")


@router.post("/{id}/submit", response_model=ApiResponse)
def submit_periodic_inspection(
    id: int,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_current_user_required)
):
    logger.info(f"[提交定期巡检] 开始: id={id}, 操作人={user_info.name}(id={user_info.id}), role={user_info.role}")
    from app.utils.work_order_utils import submit_work_order
    service = PeriodicInspectionService(db)
    try:
        inspection = submit_work_order(id, service, user_info, PeriodicInspectionPartialUpdate)
        logger.info(f"[提交定期巡检] 成功: id={id}, 工单号={inspection.inspection_id}, 新状态={inspection.status}, 操作人={user_info.name}")
        return ApiResponse.success(inspection.to_dict(), "提交成功")
    except HTTPException as e:
        logger.warning(f"[提交定期巡检] 失败: id={id}, 操作人={user_info.name}, 错误={e.detail}")
        IssueLogService(db).log_from_exception('periodic_inspection', user_info.name, user_info.id, user_info.role, OperationStage.SUBMIT, e, work_order_id=id)
        raise
    except Exception as e:
        logger.error(f"[提交定期巡检] 异常: id={id}, 操作人={user_info.name}, 错误={str(e)}", exc_info=True)
        IssueLogService(db).log_from_exception('periodic_inspection', user_info.name, user_info.id, user_info.role, OperationStage.SUBMIT, e, work_order_id=id)
        raise


@router.post("/{id}/recall", response_model=ApiResponse)
def recall_periodic_inspection(
    id: int,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_current_user_required)
):
    logger.info(f"[撤回定期巡检] 开始: id={id}, 操作人={user_info.name}(id={user_info.id}), role={user_info.role}")
    from app.utils.work_order_utils import recall_work_order
    service = PeriodicInspectionService(db)
    try:
        inspection = recall_work_order(id, service, user_info, PeriodicInspectionPartialUpdate)
        logger.info(f"[撤回定期巡检] 成功: id={id}, 工单号={inspection.inspection_id}, 新状态={inspection.status}, 操作人={user_info.name}")
        return ApiResponse.success(inspection.to_dict(), "撤回成功")
    except HTTPException as e:
        logger.warning(f"[撤回定期巡检] 失败: id={id}, 操作人={user_info.name}, 错误={e.detail}")
        IssueLogService(db).log_from_exception('periodic_inspection', user_info.name, user_info.id, user_info.role, OperationStage.RECALL, e, work_order_id=id)
        raise
    except Exception as e:
        logger.error(f"[撤回定期巡检] 异常: id={id}, 操作人={user_info.name}, 错误={str(e)}", exc_info=True)
        IssueLogService(db).log_from_exception('periodic_inspection', user_info.name, user_info.id, user_info.role, OperationStage.RECALL, e, work_order_id=id)
        raise


@router.post("/{id}/approve", response_model=ApiResponse)
def approve_periodic_inspection(
    id: int,
    dto: PeriodicInspectionApprove,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_manager_user)
):
    logger.info(f"[审批定期巡检] 开始: id={id}, 操作人={user_info.name}(id={user_info.id}), approved={dto.approved}, reject_reason={dto.reject_reason}")
    from app.utils.work_order_utils import approve_work_order
    service = PeriodicInspectionService(db)
    try:
        inspection, message = approve_work_order(id, dto, service, user_info, PeriodicInspectionPartialUpdate)
        logger.info(f"[审批定期巡检] 成功: id={id}, 工单号={inspection.inspection_id}, 新状态={inspection.status}, 操作人={user_info.name}, 消息={message}")
        return ApiResponse.success(inspection.to_dict(), message)
    except HTTPException as e:
        logger.warning(f"[审批定期巡检] 失败: id={id}, 操作人={user_info.name}, 错误={e.detail}")
        IssueLogService(db).log_from_exception('periodic_inspection', user_info.name, user_info.id, user_info.role, OperationStage.APPROVE, e, work_order_id=id)
        raise
    except Exception as e:
        logger.error(f"[审批定期巡检] 异常: id={id}, 操作人={user_info.name}, 错误={str(e)}", exc_info=True)
        IssueLogService(db).log_from_exception('periodic_inspection', user_info.name, user_info.id, user_info.role, OperationStage.APPROVE, e, work_order_id=id)
        raise


@router.delete("/{id}", response_model=ApiResponse)
def delete_periodic_inspection(
    id: int,
    db: Session = Depends(get_db),
    user_info: UserInfo = Depends(get_current_user_required)
):
    """
    删除定期巡检（软删除）
    管理员或部门经理可删除任何状态的工单
    提交人仅可删除已退回状态的工单
    """
    service = PeriodicInspectionService(db)
    logger.info(f"[删除权限校验] 定期巡检 id={id}, 操作人={user_info.name}(role={user_info.role}), is_manager={user_info.is_manager}")
    if not user_info.is_manager:
        inspection = service.get_by_id(id)
        logger.info(f"[删除权限校验] 非管理员: 工单提交人={inspection.maintenance_personnel}, 当前用户={user_info.name}, 工单状态={inspection.status}")
        if inspection.maintenance_personnel != user_info.name:
            logger.warning(f"[删除权限校验] 拒绝: 用户{user_info.name}不是工单提交人{inspection.maintenance_personnel}")
            raise HTTPException(status_code=403, detail="权限不足，只能删除自己提交的工单")
        if inspection.status != '已退回':
            logger.warning(f"[删除权限校验] 拒绝: 工单状态为{inspection.status}，仅允许删除已退回状态")
            raise HTTPException(status_code=403, detail="只能删除已退回状态的工单")
    logger.info(f"[删除权限校验] 通过: 用户{user_info.name}可以删除定期巡检 id={id}")
    service.delete(id, user_info.id, user_info.name)
    return ApiResponse.success(None, "删除成功")
