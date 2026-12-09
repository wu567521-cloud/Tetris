"""俄羅斯方塊計分模組。

可直接使用模組函式，也可以使用 ScoreTracker 管理分數、消行數與等級。
規則：
- 低速下降一格：1 分
- 直接落下一格：2 分
- 消行：依等級計算 100 / 300 / 500 / 800 分
- 超過 4 行時，每多消除一行在 800 分基礎上加 100 分
- 每消除 10 行升一級
"""


POINTS = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}


def calculate_drop_score(distance, hard_drop=False):
    """計算方塊下降的分數。"""
    if not isinstance(distance, int) or isinstance(distance, bool):
        raise TypeError("下降格數必須是整數")
    if distance < 0:
        raise ValueError("下降格數不能為負數")

    points_per_row = 2 if hard_drop else 1
    return distance * points_per_row


def calculate_line_score(cleared_lines, level=1):
    """計算消行分數；分數會乘以消行前的等級。"""
    if not isinstance(cleared_lines, int) or isinstance(cleared_lines, bool):
        raise TypeError("消行數必須是整數")
    if not isinstance(level, int) or isinstance(level, bool):
        raise TypeError("等級必須是整數")
    if cleared_lines < 0:
        raise ValueError("消行數不能為負數")
    if level < 1:
        raise ValueError("等級最小為 1")

    base_score = POINTS.get(cleared_lines)
    if base_score is None:
        base_score = POINTS[4] + (cleared_lines - 4) * POINTS[1]
    return base_score * level


class ScoreTracker:
    """保存並更新俄羅斯方塊的分數、消行數與等級。"""

    def __init__(self, lines_per_level=10):
        if not isinstance(lines_per_level, int) or isinstance(lines_per_level, bool):
            raise TypeError("升級所需行數必須是整數")
        if lines_per_level < 1:
            raise ValueError("升級所需行數至少為 1")

        self.lines_per_level = lines_per_level
        self.reset()

    def reset(self):
        self.score = 0
        self.lines = 0
        self.level = 1

    def add_soft_drop(self, distance=1):
        """低速下降分數。"""
        gain = calculate_drop_score(distance, hard_drop=False)
        self.score += gain
        return gain

    def add_hard_drop(self, distance):
        """直接落下分數。"""
        gain = calculate_drop_score(distance, hard_drop=True)
        self.score += gain
        return gain

    def clear_lines(self, cleared_lines):
        """增加消行分數與消行數，並在需要時提升等級。"""
        gain = calculate_line_score(cleared_lines, self.level)
        self.score += gain
        self.lines += cleared_lines
        self.level = 1 + self.lines // self.lines_per_level
        return gain

    def lock(self, cleared_lines=0, soft_drop_distance=0, hard_drop_distance=0):
        """一次處理下降分數和消行分數。"""
        gain = 0
        gain += calculate_drop_score(soft_drop_distance, hard_drop=False)
        gain += calculate_drop_score(hard_drop_distance, hard_drop=True)

        if not isinstance(cleared_lines, int) or isinstance(cleared_lines, bool):
            raise TypeError("消行數必須是整數")
        if cleared_lines < 0:
            raise ValueError("消行數不能為負數")

        gain += calculate_line_score(cleared_lines, self.level)
        self.score += gain
        self.lines += cleared_lines
        self.level = 1 + self.lines // self.lines_per_level
        return gain

    def get_status(self):
        return {
            "score": self.score,
            "lines": self.lines,
            "level": self.level,
        }
