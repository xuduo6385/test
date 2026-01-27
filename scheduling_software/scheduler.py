# -*- coding: utf-8 -*-
"""
排班算法模块
使用约束满足问题(CSP)方法实现排班
"""

from datetime import date
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import random
import copy

from holidays import count_workdays, get_all_days_in_range, is_workday


# 岗位定义
POSITIONS = ["选题岗1", "选题岗2", "编辑岗3", "审核机动岗4"]

# 人员定义
ALL_STAFF = ["黄婧蕾", "郑兰茜", "马欣怡", "陈轩", "林钰莹", "林文慧"]

# 约束：林文慧只能排审核机动岗4
LINWENHUI_ONLY_POSITION = "审核机动岗4"
LINWENHUI = "林文慧"

# 约束：审核机动岗4只能由这三人担任
POSITION4_ALLOWED = {"林文慧", "黄婧蕾", "郑兰茜"}

# 约束：郑兰茜审核机动岗4次数 > 黄婧蕾次数
ZHENGLANXI = "郑兰茜"
HUANGJINGLEI = "黄婧蕾"


@dataclass
class ScheduleConstraint:
    """个人排班约束"""
    person: str
    unavailable_dates: Set[date] = field(default_factory=set)  # 不可排班的日期
    required_dates: Set[date] = field(default_factory=set)     # 必须排班的日期（如林文慧的指定日期）
    only_position: Optional[str] = None                         # 只能排某个岗位


@dataclass
class ScheduleResult:
    """排班结果"""
    schedule: Dict[date, Dict[str, str]]  # {日期: {岗位: 人员}}
    statistics: Dict[str, Dict[str, int]]  # {人员: {岗位: 次数}}
    total_days: Dict[str, int]             # {人员: 总排班天数}
    workday_count: int                      # 工作日数量
    success: bool                           # 是否成功
    message: str                            # 消息


class Scheduler:
    """排班器"""

    def __init__(self, start_date: date, end_date: date):
        self.start_date = start_date
        self.end_date = end_date
        self.all_days = get_all_days_in_range(start_date, end_date)
        self.workday_count = count_workdays(start_date, end_date)
        self.constraints: Dict[str, ScheduleConstraint] = {}

        # 初始化每个人的约束
        for person in ALL_STAFF:
            self.constraints[person] = ScheduleConstraint(person=person)

        # 林文慧只能排审核机动岗4
        self.constraints[LINWENHUI].only_position = LINWENHUI_ONLY_POSITION

    def add_unavailable_date(self, person: str, d: date):
        """添加某人不可排班的日期"""
        if person in self.constraints:
            self.constraints[person].unavailable_dates.add(d)

    def add_required_date(self, person: str, d: date):
        """添加某人必须排班的日期"""
        if person in self.constraints:
            self.constraints[person].required_dates.add(d)

    def get_available_staff_for_position(self, position: str, d: date,
                                          already_assigned: Set[str]) -> List[str]:
        """
        获取某个岗位在某天可用的人员列表
        """
        available = []

        for person in ALL_STAFF:
            # 检查是否已经被分配到其他岗位
            if person in already_assigned:
                continue

            # 检查个人约束
            constraint = self.constraints[person]

            # 检查不可用日期
            if d in constraint.unavailable_dates:
                continue

            # 检查只能排某岗位的约束
            if constraint.only_position and constraint.only_position != position:
                continue

            # 检查审核机动岗4的特殊约束
            if position == "审核机动岗4" and person not in POSITION4_ALLOWED:
                continue

            available.append(person)

        return available

    def calculate_target_days(self) -> Dict[str, int]:
        """
        计算每人应上天数
        """
        # 每人应上天数 = 工作日数量
        target = {}
        for person in ALL_STAFF:
            # 计算该人员可用的工作日数
            available_workdays = 0
            for d in self.all_days:
                if is_workday(d) and d not in self.constraints[person].unavailable_dates:
                    available_workdays += 1
            target[person] = min(self.workday_count, available_workdays)
        return target

    def _score_assignment(self, person: str, position: str, d: date,
                          current_stats: Dict[str, Dict[str, int]],
                          current_totals: Dict[str, int],
                          target_days: Dict[str, int]) -> float:
        """
        评估一个分配的得分（越低越好）
        """
        score = 0.0

        # 1. 优先考虑是否是必须排班的日期
        if d in self.constraints[person].required_dates:
            score -= 1000  # 强烈偏好必须排班的日期

        # 2. 考虑总排班天数的均衡
        current_total = current_totals.get(person, 0)
        target = target_days.get(person, self.workday_count)
        deviation = current_total - target
        if deviation >= 0:
            score += deviation * 100  # 已经达到或超过目标，降低优先级

        # 3. 考虑岗位分配的均衡
        position_count = current_stats.get(person, {}).get(position, 0)
        score += position_count * 10

        # 4. 对于审核机动岗4，需要考虑郑兰茜 > 黄婧蕾的约束
        if position == "审核机动岗4":
            zheng_count = current_stats.get(ZHENGLANXI, {}).get("审核机动岗4", 0)
            huang_count = current_stats.get(HUANGJINGLEI, {}).get("审核机动岗4", 0)

            if person == ZHENGLANXI:
                # 偏好让郑兰茜多排审核机动岗4
                score -= 50
            elif person == HUANGJINGLEI:
                # 如果黄婧蕾的次数已经接近郑兰茜，降低优先级
                if huang_count >= zheng_count:
                    score += 200

        return score

    def generate_schedule(self) -> ScheduleResult:
        """
        生成排班表
        使用贪心算法 + 回溯
        """
        schedule: Dict[date, Dict[str, str]] = {}
        stats: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        totals: Dict[str, int] = defaultdict(int)
        target_days = self.calculate_target_days()

        # 按日期顺序排班
        for d in self.all_days:
            day_schedule = {}
            assigned_today: Set[str] = set()

            # 按岗位顺序分配
            # 先分配审核机动岗4（约束最多）
            positions_order = ["审核机动岗4", "选题岗1", "选题岗2", "编辑岗3"]

            for position in positions_order:
                available = self.get_available_staff_for_position(
                    position, d, assigned_today
                )

                if not available:
                    # 无法分配，返回失败
                    return ScheduleResult(
                        schedule={},
                        statistics={},
                        total_days={},
                        workday_count=self.workday_count,
                        success=False,
                        message=f"无法为 {d.strftime('%Y-%m-%d')} 的 {position} 找到可用人员"
                    )

                # 计算每个候选人的得分
                scored = []
                for person in available:
                    score = self._score_assignment(
                        person, position, d, dict(stats), dict(totals), target_days
                    )
                    scored.append((score, random.random(), person))  # 加入随机因素打破平局

                # 选择得分最低的
                scored.sort()
                selected = scored[0][2]

                day_schedule[position] = selected
                assigned_today.add(selected)
                stats[selected][position] += 1
                totals[selected] += 1

            schedule[d] = day_schedule

        # 验证郑兰茜 > 黄婧蕾的约束
        zheng_pos4 = stats.get(ZHENGLANXI, {}).get("审核机动岗4", 0)
        huang_pos4 = stats.get(HUANGJINGLEI, {}).get("审核机动岗4", 0)

        if zheng_pos4 <= huang_pos4:
            # 尝试调整
            schedule, stats, totals = self._adjust_for_constraint(
                schedule, stats, totals
            )
            zheng_pos4 = stats.get(ZHENGLANXI, {}).get("审核机动岗4", 0)
            huang_pos4 = stats.get(HUANGJINGLEI, {}).get("审核机动岗4", 0)

        message = "排班成功！"
        if zheng_pos4 <= huang_pos4:
            message += f"\n警告：郑兰茜审核机动岗4次数({zheng_pos4}) 未能大于 黄婧蕾次数({huang_pos4})"

        return ScheduleResult(
            schedule=schedule,
            statistics=dict(stats),
            total_days=dict(totals),
            workday_count=self.workday_count,
            success=True,
            message=message
        )

    def _adjust_for_constraint(self, schedule: Dict[date, Dict[str, str]],
                                stats: Dict[str, Dict[str, int]],
                                totals: Dict[str, int]) -> Tuple:
        """
        调整排班以满足郑兰茜 > 黄婧蕾的约束
        """
        # 找到黄婧蕾排审核机动岗4的日期
        huang_pos4_dates = []
        for d, day_schedule in schedule.items():
            if day_schedule.get("审核机动岗4") == HUANGJINGLEI:
                huang_pos4_dates.append(d)

        # 尝试将一些日期换成郑兰茜
        for d in huang_pos4_dates:
            # 检查郑兰茜是否可用
            if d in self.constraints[ZHENGLANXI].unavailable_dates:
                continue

            # 检查郑兰茜当天是否已经被分配到其他岗位
            day_schedule = schedule[d]
            zheng_current_pos = None
            for pos, person in day_schedule.items():
                if person == ZHENGLANXI:
                    zheng_current_pos = pos
                    break

            if zheng_current_pos is None:
                # 郑兰茜当天没有排班，这不应该发生（每人每天排1次）
                continue

            # 找一个可以和郑兰茜交换的人
            # 郑兰茜当前的岗位需要有人能接替
            # 黄婧蕾可以接替郑兰茜的岗位（如果不是审核机动岗4）
            if zheng_current_pos != "审核机动岗4":
                # 交换郑兰茜和黄婧蕾的岗位
                schedule[d][zheng_current_pos] = HUANGJINGLEI
                schedule[d]["审核机动岗4"] = ZHENGLANXI

                # 更新统计
                stats[ZHENGLANXI][zheng_current_pos] -= 1
                stats[ZHENGLANXI]["审核机动岗4"] += 1
                stats[HUANGJINGLEI]["审核机动岗4"] -= 1
                stats[HUANGJINGLEI][zheng_current_pos] += 1

                # 检查是否满足约束
                if stats[ZHENGLANXI]["审核机动岗4"] > stats[HUANGJINGLEI]["审核机动岗4"]:
                    break

        return schedule, stats, totals

    def generate_schedule_with_retry(self, max_attempts: int = 10) -> ScheduleResult:
        """
        多次尝试生成排班表，选择最优的
        """
        best_result = None
        best_score = float('inf')

        for _ in range(max_attempts):
            result = self.generate_schedule()

            if not result.success:
                continue

            # 计算得分（越低越好）
            score = 0

            # 1. 检查郑兰茜 > 黄婧蕾的约束
            zheng_pos4 = result.statistics.get(ZHENGLANXI, {}).get("审核机动岗4", 0)
            huang_pos4 = result.statistics.get(HUANGJINGLEI, {}).get("审核机动岗4", 0)
            if zheng_pos4 <= huang_pos4:
                score += 10000

            # 2. 计算总排班天数与目标的偏差
            target_days = self.calculate_target_days()
            for person, total in result.total_days.items():
                target = target_days.get(person, self.workday_count)
                score += abs(total - target) * 10

            # 3. 计算岗位分配的均衡性
            for person, pos_stats in result.statistics.items():
                values = list(pos_stats.values())
                if values:
                    avg = sum(values) / len(values)
                    variance = sum((v - avg) ** 2 for v in values) / len(values)
                    score += variance

            if score < best_score:
                best_score = score
                best_result = result

        if best_result is None:
            return ScheduleResult(
                schedule={},
                statistics={},
                total_days={},
                workday_count=self.workday_count,
                success=False,
                message="无法生成满足所有约束的排班表"
            )

        return best_result


def format_schedule_table(result: ScheduleResult) -> str:
    """
    格式化排班表为文本
    """
    if not result.success:
        return f"排班失败: {result.message}"

    lines = []
    lines.append("=" * 80)
    lines.append("排班表")
    lines.append("=" * 80)

    # 表头
    header = f"{'日期':<12} {'星期':<6}"
    for pos in POSITIONS:
        header += f" {pos:<10}"
    lines.append(header)
    lines.append("-" * 80)

    # 每日排班
    weekdays = ['一', '二', '三', '四', '五', '六', '日']
    for d in sorted(result.schedule.keys()):
        day_schedule = result.schedule[d]
        weekday = weekdays[d.weekday()]
        line = f"{d.strftime('%Y-%m-%d'):<12} 周{weekday:<4}"
        for pos in POSITIONS:
            person = day_schedule.get(pos, "-")
            line += f" {person:<10}"
        lines.append(line)

    lines.append("=" * 80)

    # 统计信息
    lines.append("\n统计信息:")
    lines.append(f"工作日数量: {result.workday_count}")
    lines.append("-" * 60)

    # 每人统计
    header = f"{'人员':<10}"
    for pos in POSITIONS:
        header += f" {pos[:4]:<6}"
    header += f" {'总计':<6}"
    lines.append(header)
    lines.append("-" * 60)

    for person in ALL_STAFF:
        line = f"{person:<10}"
        person_stats = result.statistics.get(person, {})
        for pos in POSITIONS:
            count = person_stats.get(pos, 0)
            line += f" {count:<6}"
        total = result.total_days.get(person, 0)
        line += f" {total:<6}"
        lines.append(line)

    lines.append("=" * 80)

    return "\n".join(lines)


if __name__ == "__main__":
    # 测试示例场景
    from datetime import date

    print("测试场景: 2026.1.26 - 2026.2.1")
    print("特殊需求:")
    print("  - 黄婧蕾不排1.28和2.1")
    print("  - 郑兰茜不排2.1")
    print("  - 林文慧只排审核机动岗4且排1.26、1.29、1.30、2.1")
    print()

    scheduler = Scheduler(date(2026, 1, 26), date(2026, 2, 1))

    # 黄婧蕾不排1.28和2.1
    scheduler.add_unavailable_date("黄婧蕾", date(2026, 1, 28))
    scheduler.add_unavailable_date("黄婧蕾", date(2026, 2, 1))

    # 郑兰茜不排2.1
    scheduler.add_unavailable_date("郑兰茜", date(2026, 2, 1))

    # 林文慧只排1.26、1.29、1.30、2.1（其他日期不排）
    all_dates = [date(2026, 1, 26), date(2026, 1, 27), date(2026, 1, 28),
                 date(2026, 1, 29), date(2026, 1, 30), date(2026, 1, 31), date(2026, 2, 1)]
    linwenhui_dates = {date(2026, 1, 26), date(2026, 1, 29), date(2026, 1, 30), date(2026, 2, 1)}

    for d in all_dates:
        if d not in linwenhui_dates:
            scheduler.add_unavailable_date("林文慧", d)
        else:
            scheduler.add_required_date("林文慧", d)

    result = scheduler.generate_schedule_with_retry(20)
    print(format_schedule_table(result))
