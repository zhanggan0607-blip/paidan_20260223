from app.database import Base
from app.models.customer import Customer
from app.models.customer_contact import CustomerContact
from app.models.dictionary import Dictionary
from app.models.inspection_item import InspectionItem
from app.models.maintenance_log import MaintenanceLog
from app.models.maintenance_plan import MaintenancePlan
from app.models.online_user import OnlineUser
from app.models.operation_type import OperationType
from app.models.periodic_inspection import PeriodicInspection
from app.models.periodic_inspection_record import PeriodicInspectionRecord
from app.models.personnel import Personnel
from app.models.project_info import ProjectInfo
from app.models.repair_tools import RepairToolsIssue, RepairToolsStock
from app.models.repair_tools_inbound import RepairToolsInbound
from app.models.spare_parts_inbound import SparePartsInbound
from app.models.spare_parts_stock import SparePartsStock
from app.models.spare_parts_usage import SparePartsUsage
from app.models.spot_work import SpotWork
from app.models.spot_work_worker import SpotWorkWorker
from app.models.temporary_repair import TemporaryRepair
from app.models.uploaded_file import UploadedFile
from app.models.weekly_report import WeeklyReport
from app.models.work_order_operation_log import WorkOrderOperationLog
from app.models.work_order_issue_log import WorkOrderIssueLog
from app.models.work_plan import WorkPlan

__all__ = [
    'Base',
    'PeriodicInspection',
    'PeriodicInspectionRecord',
    'TemporaryRepair',
    'SpotWork',
    'SpotWorkWorker',
    'ProjectInfo',
    'MaintenancePlan',
    'OnlineUser',
    'Personnel',
    'InspectionItem',
    'SparePartsStock',
    'SparePartsInbound',
    'SparePartsUsage',
    'WorkPlan',
    'Customer',
    'CustomerContact',
    'MaintenanceLog',
    'WeeklyReport',
    'RepairToolsStock',
    'RepairToolsIssue',
    'RepairToolsInbound',
    'WorkOrderOperationLog',
    'WorkOrderIssueLog',
    'OperationType',
    'Dictionary',
    'UploadedFile',
]
