"""
零星用工服务
提供零星用工业务逻辑处理
"""
import json
import re
from app.utils.logging_config import get_logger
from datetime import datetime
from typing import Any

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.services.base import BaseService
from app.exceptions import DuplicateException, NotFoundException, ValidationException
from app.models.spot_work import SpotWork
from app.models.spot_work_worker import SpotWorkWorker
from app.repositories.spot_work import SpotWorkRepository
from app.schemas.spot_work import SpotWorkCreate, SpotWorkUpdate
from app.services.sync_service import PLAN_TYPE_SPOTWORK, SyncService
from app.utils.date_utils import parse_datetime
from app.utils.dictionary_helper import get_default_spot_work_status
from app.utils.work_order_id_generator import generate_spot_work_id

logger = get_logger(__name__)


class SpotWorkService(BaseService):
    """
    零星用工服务
    提供零星用工的增删改查等业务逻辑
    """

    def __init__(self, db: Session):
        self.repository = SpotWorkRepository(db)
        self.sync_service = SyncService(db)
        super().__init__(db)

    def get_all(
        self,
        page: int = 0,
        size: int = 10,
        project_name: str | None = None,
        work_id: str | None = None,
        status: str | None = None,
        maintenance_personnel: str | None = None
    ) -> tuple[list[SpotWork], int]:
        """
        分页获取零星用工列表

        Args:
            page: 页码
            size: 每页数量
            project_name: 项目名称
            work_id: 工单编号
            status: 状态
            maintenance_personnel: 运维人员

        Returns:
            (工单列表, 总数)
        """
        return self.repository.find_all(
            page, size, project_name, work_id, status, maintenance_personnel
        )

    def get_by_id(self, id: int) -> SpotWork:
        """
        根据ID获取零星用工

        Args:
            id: 工单ID

        Returns:
            工单对象

        Raises:
            NotFoundException: 工单不存在
        """
        work = self.repository.find_by_id(id)
        if not work:
            raise NotFoundException("用工单不存在")
        return work

    def get_by_work_id(self, work_id: str) -> SpotWork:
        """
        根据工单编号获取零星用工

        Args:
            work_id: 工单编号

        Returns:
            工单对象

        Raises:
            NotFoundException: 工单不存在
        """
        work = self.repository.find_by_work_id(work_id)
        if not work:
            raise NotFoundException("用工单不存在")
        return work

    def generate_work_id(self, project_id: str) -> str:
        """
        生成工单编号（使用数据库序列保证并发安全）

        Args:
            project_id: 项目编号

        Returns:
            工单编号
        """
        return generate_spot_work_id(self._db, project_id)

    def create(self, dto: SpotWorkCreate, operator_id: int | None = None, operator_name: str | None = None) -> SpotWork:
        """
        创建零星用工

        Args:
            dto: 创建数据传输对象
            operator_id: 操作者ID
            operator_name: 操作者名称

        Returns:
            创建的工单对象

        Raises:
            DuplicateException: 工单编号已存在
        """
        work_id = dto.work_id
        if work_id and self.repository.exists_by_work_id(work_id):
            logger.warning(f"[create] 工单编号重复: work_id={work_id}")
            raise DuplicateException("用工单编号已存在")

        if not work_id:
            work_id = self.generate_work_id(dto.project_id)

        default_status = get_default_spot_work_status(self._db)
        logger.info(
            f"[create] 创建零星用工: work_id={work_id}, project_id={dto.project_id}, "
            f"project_name={dto.project_name}, status={dto.status or default_status}, "
            f"maintenance_personnel={dto.maintenance_personnel}"
        )

        photos_value = dto.photos if dto.photos is not None else None

        work = SpotWork(
            work_id=work_id,
            project_id=dto.project_id,
            project_name=dto.project_name,
            plan_start_date=parse_datetime(dto.plan_start_date),
            plan_end_date=parse_datetime(dto.plan_end_date),
            client_name=dto.client_name,
            client_contact=dto.client_contact,
            client_contact_info=dto.client_contact_info,
            maintenance_personnel=dto.maintenance_personnel,
            work_content=dto.work_content,
            photos=photos_value,
            signature=dto.signature,
            status=dto.status or default_status,
            remarks=dto.remarks
        )

        result = self.repository.create(work)
        self.sync_service.sync_order_to_work_plan(PLAN_TYPE_SPOTWORK, result)

        if operator_name and result.id:
            self._create_operation_log(
                work_order_type='spot_work',
                work_order_id=result.id,
                work_order_no=result.work_id,
                operator_name=operator_name,
                operator_id=operator_id,
                operation_type='create',
                operation_type_name='创建',
                remark='创建零星用工工单'
            )

        self._db.commit()
        return result

    def update(
        self,
        id: int,
        dto: SpotWorkUpdate,
        operator_id: int | None = None,
        operator_name: str | None = None
    ) -> SpotWork:
        """
        更新零星用工

        Args:
            id: 工单ID
            dto: 更新数据传输对象
            operator_id: 操作人ID
            operator_name: 操作人姓名

        Returns:
            更新后的工单对象

        Raises:
            NotFoundException: 工单不存在
            DuplicateException: 工单编号已存在
        """
        existing_work = self.get_by_id(id)

        if existing_work.work_id != dto.work_id and self.repository.exists_by_work_id(dto.work_id):
            raise DuplicateException("用工单编号已存在")

        photos_value = dto.photos if dto.photos is not None else None

        existing_work.work_id = dto.work_id
        existing_work.project_id = dto.project_id
        existing_work.project_name = dto.project_name
        existing_work.plan_start_date = parse_datetime(dto.plan_start_date)
        existing_work.plan_end_date = parse_datetime(dto.plan_end_date)
        existing_work.client_name = dto.client_name
        existing_work.client_contact = dto.client_contact
        existing_work.client_contact_info = dto.client_contact_info
        existing_work.maintenance_personnel = dto.maintenance_personnel
        existing_work.work_content = dto.work_content
        existing_work.photos = photos_value
        existing_work.signature = dto.signature
        existing_work.status = dto.status
        existing_work.remarks = dto.remarks

        result = self.repository.update(existing_work)
        self.sync_service.sync_order_to_work_plan(PLAN_TYPE_SPOTWORK, result)
        self._db.commit()
        return result

    def partial_update(
        self,
        id: int,
        dto,
        operator_id: int | None = None,
        operator_name: str | None = None
    ) -> SpotWork:
        """
        部分更新零星用工

        Args:
            id: 工单ID
            dto: 部分更新数据传输对象
            operator_id: 操作人ID
            operator_name: 操作人姓名

        Returns:
            更新后的工单对象

        Raises:
            NotFoundException: 工单不存在
            DuplicateException: 工单编号已存在
        """
        existing_work = self.get_by_id(id)
        old_status = existing_work.status

        logger.debug(
            f"[零星用工partial_update 开始] id={id}, 工单号={existing_work.work_id}, "
            f"当前状态={old_status}, 责任人={existing_work.maintenance_personnel}, "
            f"操作人={operator_name}(id={operator_id}), dto.status={dto.status}"
        )

        if dto.work_id is not None:
            if existing_work.work_id != dto.work_id and self.repository.exists_by_work_id(dto.work_id):
                raise DuplicateException("用工单编号已存在")
            existing_work.work_id = dto.work_id
        if dto.project_id is not None:
            existing_work.project_id = dto.project_id
        if dto.project_name is not None:
            existing_work.project_name = dto.project_name
        if dto.plan_start_date is not None:
            existing_work.plan_start_date = parse_datetime(dto.plan_start_date)
        if dto.plan_end_date is not None:
            existing_work.plan_end_date = parse_datetime(dto.plan_end_date)
        if dto.client_name is not None:
            existing_work.client_name = dto.client_name
        if dto.client_contact is not None:
            existing_work.client_contact = dto.client_contact
        if dto.client_contact_info is not None:
            existing_work.client_contact_info = dto.client_contact_info
        if dto.maintenance_personnel is not None:
            existing_work.maintenance_personnel = dto.maintenance_personnel
        if dto.work_content is not None:
            existing_work.work_content = dto.work_content
        if dto.photos is not None:
            existing_work.photos = dto.photos
        if dto.signature is not None:
            existing_work.signature = dto.signature
        if dto.status is not None:
            existing_work.status = dto.status
            if dto.status == '已完成' and not existing_work.actual_completion_date:
                existing_work.actual_completion_date = datetime.now()
        if dto.remarks is not None:
            existing_work.remarks = dto.remarks
        if dto.reject_reason is not None:
            existing_work.reject_reason = dto.reject_reason

        result = self.repository.update(existing_work)
        self.sync_service.sync_order_to_work_plan(PLAN_TYPE_SPOTWORK, result)

        if dto.status is not None and old_status != dto.status:
            logger.info(
                f"[零星用工状态变更] id={id}, 工单号={result.work_id}, "
                f"{old_status} -> {dto.status}, 操作人={operator_name}(id={operator_id})"
            )
            if operator_name:
                self._log_status_transition(
                    result.id, result.work_id,
                    old_status, dto.status,
                    operator_id, operator_name, dto.reject_reason,
                    'spot_work', '零星用工单'
                )

        self._db.commit()
        return result

    def _log_status_transition(
        self,
        work_order_id: int,
        work_order_no: str,
        old_status: str,
        new_status: str,
        operator_id: int | None,
        operator_name: str | None,
        reject_reason: str | None,
        order_type: str,
        order_type_name: str
    ) -> None:
        """记录工单状态流转操作日志"""
        transitions = {
            ('执行中', '待确认'): ('submit', '提交', '员工提交工单'),
            ('待确认', '执行中'): ('recall', '撤回', '员工撤回工单'),
            ('待确认', '已完成'): ('approve', '审批通过', '部门经理审批通过'),
            ('待确认', '已退回'): ('reject', '审批退回', f'部门经理审批退回，原因：{reject_reason or "无"}'),
        }
        transition = transitions.get((old_status, new_status))
        if not transition:
            logger.info(f"状态变更未匹配标准操作类型: {old_status} -> {new_status}, 工单={work_order_no}")
            return

        operation_type, operation_type_name_cn, remark = transition
        self._create_operation_log(
            work_order_type=order_type,
            work_order_id=work_order_id,
            work_order_no=work_order_no,
            operator_name=operator_name,
            operator_id=operator_id,
            operation_type=operation_type,
            operation_type_name=operation_type_name_cn,
            remark=remark
        )
        logger.info(f"[操作日志] {order_type_name} {work_order_no} 状态变更: {old_status} -> {new_status}, 操作人={operator_name}, 类型={operation_type}")

    def delete(self, id: int, user_id: int = None, operator_name: str = None) -> None:
        """
        软删除零星用工单

        Args:
            id: 工单ID
            user_id: 执行删除的用户ID
            operator_name: 操作者名称

        Raises:
            NotFoundException: 工单不存在
        """
        work = self.get_by_id(id)
        self.sync_service.sync_order_to_work_plan(PLAN_TYPE_SPOTWORK, work, is_delete=True, user_id=user_id)

        if operator_name and work.id:
            self._create_operation_log(
                work_order_type='spot_work',
                work_order_id=work.id,
                work_order_no=work.work_id,
                operator_name=operator_name,
                operator_id=user_id,
                operation_type='delete',
                operation_type_name='删除',
                remark=f'删除零星用工单 {work.work_id}'
            )

        self.repository.soft_delete(work, user_id)
        self._db.commit()

    def get_all_unpaginated(self) -> list[SpotWork]:
        """
        获取所有零星用工（不分页）

        Returns:
            工单列表
        """
        return self.repository.find_all_unpaginated()

    def get_all_with_workers(
        self,
        page: int = 0,
        size: int = 10,
        project_name: str | None = None,
        work_id: str | None = None,
        status: str | None = None,
        maintenance_personnel: str | None = None,
        statuses: list[str] | None = None,
        year: int | None = None
    ) -> tuple[list[dict[str, Any]], int]:
        items, total = self.repository.find_all(
            page, size, project_name, work_id, status, maintenance_personnel,
            statuses=statuses, year=year
        )

        if not items:
            return [], total

        project_ids = [item.project_id for item in items]

        date_filters = []
        for item in items:
            if item.plan_start_date and item.plan_end_date:
                date_filters.append(
                    and_(
                        SpotWorkWorker.project_id == item.project_id,
                        func.date(SpotWorkWorker.start_date) == item.plan_start_date.date(),
                        func.date(SpotWorkWorker.end_date) == item.plan_end_date.date()
                    )
                )
            elif item.plan_start_date:
                date_filters.append(
                    and_(
                        SpotWorkWorker.project_id == item.project_id,
                        func.date(SpotWorkWorker.start_date) == item.plan_start_date.date()
                    )
                )

        all_workers = self.repository.find_workers_by_conditions(project_ids, date_filters)

        worker_map = {}
        for worker in all_workers:
            key = (
                worker.project_id,
                worker.start_date.date() if worker.start_date else None,
                worker.end_date.date() if worker.end_date else None
            )
            if key not in worker_map:
                worker_map[key] = []
            worker_map[key].append(worker)

        items_dict = []
        for item in items:
            item_dict = item.to_list_dict()

            key = (
                item.project_id,
                item.plan_start_date.date() if item.plan_start_date else None,
                item.plan_end_date.date() if item.plan_end_date else None
            )
            workers = worker_map.get(key, [])
            worker_count = len(workers)

            days = 0
            if item.plan_start_date and item.plan_end_date:
                delta = (item.plan_end_date - item.plan_start_date).days + 1
                days = max(0, delta)

            item_dict['worker_count'] = worker_count
            item_dict['work_days'] = days * worker_count
            items_dict.append(item_dict)

        return items_dict, total

    def get_by_id_with_workers(self, id: int) -> dict[str, Any]:
        """
        根据ID获取零星用工（包含工人信息）

        Args:
            id: 工单ID

        Returns:
            工单字典

        Raises:
            NotFoundException: 工单不存在
        """
        work = self.get_by_id(id)
        work_dict = work.to_dict(use_detail_overrides=True)

        plan_start = work.plan_start_date.date() if work.plan_start_date else None
        plan_end = work.plan_end_date.date() if work.plan_end_date else None

        workers = self.repository.find_workers_for_spot_work(
            work.project_id, plan_start, plan_end
        )

        worker_count = len(workers)

        days = 0
        if work.plan_start_date and work.plan_end_date:
            delta = (work.plan_end_date - work.plan_start_date).days + 1
            days = max(0, delta)

        work_dict['worker_count'] = worker_count
        work_dict['work_days'] = days * worker_count
        work_dict['workers'] = [w.to_dict() for w in workers]

        return work_dict

    def get_workers_by_project_and_date(
        self,
        project_id: str,
        start_date: str,
        end_date: str,
        unlinked_only: bool = False
    ) -> list[SpotWorkWorker]:
        return self.repository.find_workers_by_project_and_date(project_id, start_date, end_date, unlinked_only=unlinked_only)

    def get_all_workers(self) -> list[dict]:
        subquery = self.db.query(
            SpotWorkWorker.id_card_number,
            func.max(SpotWorkWorker.id).label('max_id')
        ).group_by(
            SpotWorkWorker.id_card_number
        ).subquery()

        workers = self.db.query(SpotWorkWorker).join(
            subquery,
            SpotWorkWorker.id == subquery.c.max_id
        ).all()

        result = []
        for w in workers:
            id_card = w.id_card_number or ""
            masked_id_card = id_card[:3] + "****" + id_card[-4:] if len(id_card) >= 7 else id_card
            result.append({
                "name": w.name,
                "gender": w.gender,
                "birthDate": w.birth_date,
                "address": w.address,
                "idCardNumber": masked_id_card,
                "issuingAuthority": w.issuing_authority,
                "validPeriod": w.valid_period,
                "idCardFront": w.id_card_front,
                "idCardBack": w.id_card_back
            })
        return result

    def save_workers(
        self,
        project_id: str,
        project_name: str,
        start_date: str | None,
        end_date: str | None,
        workers_data: list[dict[str, Any]]
    ) -> tuple[int, int]:
        """
        保存施工人员信息

        Args:
            project_id: 项目编号
            project_name: 项目名称
            start_date: 开始日期
            end_date: 结束日期
            workers_data: 工人数据列表

        Returns:
            (保存数量, 跳过数量)

        Raises:
            ValidationException: 身份证验证失败或身份证已存在
        """
        from app.utils.id_card_validator import validate_id_card

        logger.info(
            f"[save_workers] 开始保存: project_id={project_id}, project_name={project_name}, "
            f"start_date={start_date}, end_date={end_date}, workers_count={len(workers_data)}"
        )

        try:
            start = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
            end = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None
        except Exception as e:
            logger.error(f"日期解析错误: {e}")
            start = None
            end = None

        seen_id_cards: set[str] = set()
        for worker_data in workers_data:
            id_card = worker_data.get('idCardNumber', '')
            if id_card in seen_id_cards:
                raise ValidationException(
                    f"提交的数据中存在重复的身份证号码：{self._mask_id_card(id_card)}，同一工单中同一身份证只能上传一次"
                )
            seen_id_cards.add(id_card)

        saved_count = 0
        skipped_count = 0
        workers_to_create = []

        for worker_data in workers_data:
            is_valid, id_card_msg, birth_date_from_id, gender_from_id = validate_id_card(
                worker_data.get('idCardNumber', '')
            )
            if not is_valid:
                raise ValidationException(
                    f"施工人员'{worker_data.get('name')}'的身份证号码无效: {id_card_msg}"
                )

            birth_date = worker_data.get('birthDate')
            if birth_date_from_id and birth_date:
                normalized_birth = birth_date.replace('年', '-').replace('月', '-').replace('日', '').replace('/', '-').strip()
                if re.match(r'^\d{8}$', normalized_birth):
                    normalized_birth = f"{normalized_birth[:4]}-{normalized_birth[4:6]}-{normalized_birth[6:8]}"
                if normalized_birth != birth_date_from_id:
                    raise ValidationException(
                        f"施工人员'{worker_data.get('name')}'的身份证号码与出生日期不匹配，根据身份证应为{birth_date_from_id}"
                    )

            gender = worker_data.get('gender')
            if gender_from_id and gender:
                normalized_gender = gender.strip()
                if normalized_gender in ('M', '1'):
                    normalized_gender = '男'
                elif normalized_gender in ('F', '0', '2'):
                    normalized_gender = '女'
                if normalized_gender != gender_from_id:
                    raise ValidationException(
                        f"施工人员'{worker_data.get('name')}'的身份证号码与性别不匹配，根据身份证应为{gender_from_id}"
                    )

            id_card_number = worker_data.get('idCardNumber', '')
            masked_id_card = self._mask_id_card(id_card_number)

            existing_in_work = self.repository.find_worker_in_same_work(
                project_id=project_id,
                id_card_number=id_card_number,
                start_date=start,
                end_date=end
            )
            if existing_in_work:
                logger.info(
                    f"施工人员已存在且已关联工单，跳过: name={worker_data.get('name')}, "
                    f"id_card={masked_id_card}, existing_name={existing_in_work.name}"
                )
                skipped_count += 1
                continue

            existing_unlinked = self.repository.find_worker_in_same_work(
                project_id=project_id,
                id_card_number=id_card_number,
                start_date=start,
                end_date=end,
                include_unlinked=True
            )
            if existing_unlinked:
                if existing_unlinked.spot_work_id is None:
                    # 未关联工单的工人记录，更新信息而不是跳过
                    logger.info(
                        f"施工人员已存在但未关联工单，更新记录: name={worker_data.get('name')}, "
                        f"id_card={masked_id_card}"
                    )
                    existing_unlinked.name = worker_data.get('name', existing_unlinked.name)
                    existing_unlinked.gender = worker_data.get('gender', existing_unlinked.gender)
                    existing_unlinked.birth_date = worker_data.get('birthDate', existing_unlinked.birth_date)
                    existing_unlinked.address = worker_data.get('address', existing_unlinked.address)
                    existing_unlinked.issuing_authority = worker_data.get('issuingAuthority', existing_unlinked.issuing_authority)
                    existing_unlinked.valid_period = worker_data.get('validPeriod', existing_unlinked.valid_period)
                    existing_unlinked.id_card_front = worker_data.get('idCardFront', existing_unlinked.id_card_front)
                    existing_unlinked.id_card_back = worker_data.get('idCardBack', existing_unlinked.id_card_back)
                    existing_unlinked.project_name = project_name
                    saved_count += 1
                    continue
                else:
                    logger.info(
                        f"施工人员已存在且已关联工单，跳过重复创建: name={worker_data.get('name')}, "
                        f"id_card={masked_id_card}, spot_work_id={existing_unlinked.spot_work_id}"
                    )
                    skipped_count += 1
                    continue

            reuse_check = self.repository.check_worker_can_be_reused(id_card_number)
            
            if reuse_check['exists'] and not reuse_check['can_reuse']:
                worker_info = reuse_check['worker_info']
                work_status = reuse_check['work_status']
                work_id = reuse_check.get('work_id', '')
                logger.info(
                    f"身份证号码已存在且工单未完成，跳过: name={worker_data.get('name')}, "
                    f"id_card={masked_id_card}, "
                    f"existing_name={worker_info['name']}, "
                    f"existing_project={worker_info['project_name']}, "
                    f"work_id={work_id}, work_status={work_status}"
                )
                skipped_count += 1
                continue
            elif reuse_check['exists'] and reuse_check['can_reuse']:
                logger.info(
                    f"身份证号码已存在但工单已完成，允许复用: name={worker_data.get('name')}, "
                    f"id_card={masked_id_card}"
                )

            logger.info(f"准备保存施工人员: name={worker_data.get('name')}")
            worker = SpotWorkWorker(
                project_id=project_id,
                project_name=project_name,
                start_date=start,
                end_date=end,
                name=worker_data.get('name'),
                gender=worker_data.get('gender'),
                birth_date=worker_data.get('birthDate'),
                address=worker_data.get('address'),
                id_card_number=worker_data.get('idCardNumber'),
                issuing_authority=worker_data.get('issuingAuthority'),
                valid_period=worker_data.get('validPeriod'),
                id_card_front=worker_data.get('idCardFront'),
                id_card_back=worker_data.get('idCardBack')
            )
            workers_to_create.append(worker)
            saved_count += 1

        if workers_to_create:
            self.repository.create_workers_batch(workers_to_create)
            self._db.commit()
            logger.info(f"[save_workers] 施工人员已提交到数据库，新增 {saved_count} 条")
        else:
            logger.warning(f"[save_workers] 没有需要新增的施工人员，全部 {skipped_count} 条为重复数据")

        logger.info(f"[save_workers] 保存完成: 新增={saved_count}, 跳过={skipped_count}, project_id={project_id}")
        return saved_count, skipped_count

    @staticmethod
    def _mask_id_card(id_card: str) -> str:
        if not id_card or len(id_card) < 7:
            return '***'
        return f"{id_card[:3]}****{id_card[-4:]}"

    def delete_worker(self, worker_id: int) -> bool:
        worker = self.repository.db.query(SpotWorkWorker).filter(SpotWorkWorker.id == worker_id).first()
        if not worker:
            logger.warning(f"施工人员不存在: id={worker_id}")
            return False
        if worker.spot_work_id is not None:
            logger.warning(f"施工人员已关联工单，无法删除: id={worker_id}, spot_work_id={worker.spot_work_id}")
            raise ValidationException("该施工人员已关联工单，无法删除")
        deleted = self.repository.delete_worker(worker_id)
        if deleted:
            self._db.commit()
            logger.info(f"已删除施工人员: id={worker_id}")
        return deleted

    def quick_fill(
        self,
        project_id: str,
        project_name: str,
        plan_start_date: str,
        plan_end_date: str,
        work_content: str | None = None,
        remark: str | None = None,
        client_contact: str | None = None,
        client_contact_info: str | None = None,
        photos: list[str] | str | None = None,
        signature: str | None = None,
        maintenance_personnel: str | None = None,
        operator_id: int | None = None,
        operator_name: str | None = None
    ) -> SpotWork:
        """
        快速填报零星用工

        Args:
            project_id: 项目编号
            project_name: 项目名称
            plan_start_date: 计划开始日期
            plan_end_date: 计划结束日期
            work_content: 工作内容
            remark: 备注
            client_contact: 客户联系人
            client_contact_info: 客户联系电话
            photos: 现场图片
            signature: 签字图片
            maintenance_personnel: 运维人员
            operator_id: 操作者ID
            operator_name: 操作者名称

        Returns:
            创建的工单对象
        """
        work_id = self.generate_work_id(project_id)
        logger.info(
            f"[quick-fill] 开始快速填报: project_id={project_id}, project_name={project_name}, "
            f"plan_start_date={plan_start_date}, plan_end_date={plan_end_date}, "
            f"work_content={'已填写' if work_content else '空'}, "
            f"maintenance_personnel={maintenance_personnel}, operator={operator_name}, "
            f"generated_work_id={work_id}"
        )

        photos_list = None
        if photos:
            if isinstance(photos, str):
                try:
                    photos_list = json.loads(photos)
                except (json.JSONDecodeError, TypeError) as e:
                    logger.warning(f"Failed to parse photos JSON: {e}")
                    photos_list = None
            elif isinstance(photos, list):
                photos_list = photos

        create_dto = SpotWorkCreate(
            work_id=work_id,
            project_id=project_id,
            project_name=project_name,
            plan_start_date=plan_start_date,
            plan_end_date=plan_end_date,
            client_name='',
            client_contact=client_contact,
            client_contact_info=client_contact_info,
            maintenance_personnel=maintenance_personnel,
            work_content=work_content,
            photos=photos_list,
            signature=signature,
            status='待确认',
            remarks=remark
        )

        work = self.create(create_dto, operator_id, operator_name)
        logger.info(f"[quick-fill] 工单创建完成: work_id={work.work_id}, id={work.id}, status={work.status}")

        if work.id:
            linked_count = self._link_workers_to_spot_work(
                spot_work_id=work.id,
                project_id=project_id,
                start_date=plan_start_date,
                end_date=plan_end_date
            )
            logger.info(f"[quick-fill] 工人关联完成: work_id={work.work_id}, linked_count={linked_count}")
        else:
            logger.warning(f"[quick-fill] 工单创建后 id 为空: work_id={work.work_id}")

        if operator_name and work.id:
            self._create_operation_log(
                work_order_type='spot_work',
                work_order_id=work.id,
                work_order_no=work.work_id,
                operator_name=operator_name,
                operator_id=operator_id,
                operation_type='submit',
                operation_type_name='提交',
                remark='员工提交工单'
            )

        self._db.commit()
        logger.info(f"快速填报完成，工单号：{work.work_id}")

        return work

    def _link_workers_to_spot_work(
        self,
        spot_work_id: int,
        project_id: str,
        start_date: str,
        end_date: str
    ) -> int:
        """
        将工人关联到工单

        Args:
            spot_work_id: 工单ID
            project_id: 项目编号
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            关联的工人数量
        """
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else None
            end = datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else None
        except Exception as e:
            logger.error(f"日期解析错误: start_date={start_date}, end_date={end_date}, error={e}")
            return 0

        logger.info(f"关联工人查询参数: project_id={project_id}, start_date={start}, end_date={end}")

        workers = self.repository.find_workers_by_project_and_date(
            project_id=project_id,
            start_date=str(start) if start else None,
            end_date=str(end) if end else None
        )

        logger.info(f"查询到工人总数: {len(workers)}")

        linked_count = 0
        already_linked_count = 0
        for worker in workers:
            if worker.spot_work_id is None:
                worker.spot_work_id = spot_work_id
                linked_count += 1
            else:
                already_linked_count += 1

        logger.info(f"工人关联结果: 新关联={linked_count}, 已关联其他工单={already_linked_count}")

        return linked_count
