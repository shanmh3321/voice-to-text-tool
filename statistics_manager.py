import json
import os
from datetime import datetime, timedelta
from pathlib import Path

class StatisticsManager:
    """统计数据管理器"""

    def __init__(self, stats_file="statistics.json"):
        self.stats_file = stats_file
        self.data = self.load_statistics()

    def load_statistics(self):
        """加载统计数据"""
        default_data = {
            "daily": {},
            "total": {
                "count": 0,
                "chars": 0
            }
        }

        try:
            if os.path.exists(self.stats_file):
                with open(self.stats_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 确保数据结构完整
                    if 'daily' not in data:
                        data['daily'] = {}
                    if 'total' not in data:
                        data['total'] = {"count": 0, "chars": 0}
                    return data
            else:
                return default_data
        except Exception as e:
            print(f"加载统计数据失败: {e}")
            return default_data

    def save_statistics(self):
        """保存统计数据"""
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(self.stats_file) if os.path.dirname(self.stats_file) else '.', exist_ok=True)

            with open(self.stats_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存统计数据失败: {e}")

    def record_conversion(self, text_length):
        """记录一次转换"""
        today = datetime.now().strftime('%Y-%m-%d')

        # 更新每日统计
        if today not in self.data['daily']:
            self.data['daily'][today] = {
                "count": 0,
                "chars": 0
            }

        self.data['daily'][today]['count'] += 1
        self.data['daily'][today]['chars'] += text_length

        # 更新总计统计
        self.data['total']['count'] += 1
        self.data['total']['chars'] += text_length

        # 保存数据
        self.save_statistics()

    def get_week_statistics(self):
        """获取近一周的统计数据"""
        today = datetime.now()
        week_data = []
        today_stats = {"count": 0, "chars": 0}
        week_stats = {"count": 0, "chars": 0}

        for i in range(7):
            date = today - timedelta(days=i)
            date_str = date.strftime('%Y-%m-%d')

            if date_str in self.data['daily']:
                day_data = self.data['daily'][date_str]
            else:
                day_data = {"count": 0, "chars": 0}

            week_data.append({
                "date": date_str,
                "count": day_data["count"],
                "chars": day_data["chars"]
            })

            if i == 0:
                today_stats = day_data.copy()

            week_stats["count"] += day_data["count"]
            week_stats["chars"] += day_data["chars"]

        # 反转数组，使日期从早到晚
        week_data.reverse()

        return {
            "daily": week_data,
            "today": today_stats,
            "week": week_stats
        }

    def get_month_statistics(self):
        """获取近一月的统计数据"""
        today = datetime.now()
        month_data = []

        for i in range(30):
            date = today - timedelta(days=i)
            date_str = date.strftime('%Y-%m-%d')

            if date_str in self.data['daily']:
                day_data = self.data['daily'][date_str]
            else:
                day_data = {"count": 0, "chars": 0}

            month_data.append({
                "date": date_str,
                "count": day_data["count"],
                "chars": day_data["chars"]
            })

        # 反转数组，使日期从早到晚
        month_data.reverse()

        return month_data

    def get_total_statistics(self):
        """获取总体统计数据"""
        return self.data['total'].copy()

    def clean_old_data(self, days_to_keep=90):
        """清理旧数据，只保留指定天数的数据"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        cutoff_str = cutoff_date.strftime('%Y-%m-%d')

        # 删除超过保留期的数据
        keys_to_delete = []
        for date_str in self.data['daily'].keys():
            if date_str < cutoff_str:
                keys_to_delete.append(date_str)

        for key in keys_to_delete:
            del self.data['daily'][key]

        # 重新计算总计
        total_count = 0
        total_chars = 0
        for day_data in self.data['daily'].values():
            total_count += day_data['count']
            total_chars += day_data['chars']

        self.data['total'] = {
            "count": total_count,
            "chars": total_chars
        }

        # 保存更新后的数据
        self.save_statistics()

    def export_to_csv(self, filename=None):
        """导出统计数据为CSV格式"""
        if filename is None:
            filename = f"statistics_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("日期,转换次数,转换字数\n")

                for date_str in sorted(self.data['daily'].keys()):
                    day_data = self.data['daily'][date_str]
                    f.write(f"{date_str},{day_data['count']},{day_data['chars']}\n")

            return filename
        except Exception as e:
            print(f"导出CSV失败: {e}")
            return None

    def get_summary_report(self):
        """获取统计摘要报告"""
        week_stats = self.get_week_statistics()
        total_stats = self.get_total_statistics()

        # 计算平均值
        week_avg_count = week_stats["week"]["count"] / 7
        week_avg_chars = week_stats["week"]["chars"] / 7

        # 找出最活跃的一天
        most_active_day = None
        max_count = 0
        for day_data in week_stats["daily"]:
            if day_data["count"] > max_count:
                max_count = day_data["count"]
                most_active_day = day_data

        return {
            "week": week_stats["week"],
            "today": week_stats["today"],
            "total": total_stats,
            "week_avg": {
                "count": round(week_avg_count, 1),
                "chars": round(week_avg_chars)
            },
            "most_active_day": most_active_day
        }