"""生成 UML 设计图（用例图 / 类图 / 状态图）的 SVG 源文件。

作者：裴杞涵 2024214392

用法：
    python docs/uml/generate_diagrams.py

生成结果保存在 docs/uml/images/ 目录，可直接插入实验报告，
也可用浏览器打开后另存为 PNG（报告中贴 PNG 更稳妥）。
"""
from __future__ import annotations

import math
import pathlib

OUT_DIR = pathlib.Path(__file__).resolve().parent / "images"

FONT = "'Microsoft YaHei','Segoe UI',SimHei,sans-serif"
INK = "#1f2933"
MUTED = "#6b7785"
LINE = "#44526b"
ACCENT = "#3b5bdb"
FILL_UC = "#eef2ff"
FILL_CLASS = "#ffffff"
FILL_HEAD = "#e8edfb"
FILL_STATE = "#f5f7fb"


class Canvas:
    """极简 SVG 画布，提供画线/画框/写字等基础能力。"""

    def __init__(self, width: int, height: int, title: str):
        self.width = width
        self.height = height
        self.title = title
        self.items: list[str] = []

    # ---------------- 基础图元 ----------------
    def add(self, markup: str) -> None:
        self.items.append(markup)

    def rect(self, x, y, w, h, fill="none", stroke=LINE, rx=0, dash=None, width=1.4):
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"{dash_attr}/>'
        )

    def ellipse(self, cx, cy, rx, ry, fill=FILL_UC, stroke=ACCENT):
        self.add(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5"/>'
        )

    def circle(self, cx, cy, r, fill=INK):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>')

    def text(self, x, y, content, size=15, anchor="middle", weight="normal",
             color=INK, style="normal"):
        self.add(
            f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'text-anchor="{anchor}" font-weight="{weight}" font-style="{style}" '
            f'fill="{color}">{content}</text>'
        )

    def line(self, x1, y1, x2, y2, dash=None, width=1.5, color=LINE):
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}"{dash_attr}/>'
        )

    def polyline(self, points, dash=None, width=1.5, color=LINE):
        pts = " ".join(f"{x},{y}" for x, y in points)
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"'
            f'{dash_attr} stroke-linejoin="round"/>'
        )

    def arrow(self, x1, y1, x2, y2, dash=None, head="solid", color=LINE, width=1.5):
        """从 (x1,y1) 指向 (x2,y2) 的箭头。head=solid|open|none。"""
        self.line(x1, y1, x2, y2, dash=dash, width=width, color=color)
        angle = math.atan2(y2 - y1, x2 - x1)
        if head == "solid":
            size = 11
            spread = math.radians(22)
            p1 = (x2 - size * math.cos(angle - spread), y2 - size * math.sin(angle - spread))
            p2 = (x2 - size * math.cos(angle + spread), y2 - size * math.sin(angle + spread))
            self.add(
                f'<polygon points="{x2},{y2} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" '
                f'fill="{color}"/>'
            )
        elif head == "open":
            size = 13
            spread = math.radians(24)
            p1 = (x2 - size * math.cos(angle - spread), y2 - size * math.sin(angle - spread))
            p2 = (x2 - size * math.cos(angle + spread), y2 - size * math.sin(angle + spread))
            self.add(
                f'<polyline points="{p1[0]:.1f},{p1[1]:.1f} {x2},{y2} {p2[0]:.1f},{p2[1]:.1f}" '
                f'fill="none" stroke="{color}" stroke-width="{width}"/>'
            )

    def hollow_triangle(self, tip_x, tip_y, angle_deg, size=14):
        """空心三角（UML 继承/实现）三角尖端指向父类。"""
        a = math.radians(angle_deg)
        spread = math.radians(26)
        p1 = (tip_x + size * math.cos(a - spread), tip_y + size * math.sin(a - spread))
        p2 = (tip_x + size * math.cos(a + spread), tip_y + size * math.sin(a + spread))
        self.add(
            f'<polygon points="{tip_x},{tip_y} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" '
            f'fill="#ffffff" stroke="{LINE}" stroke-width="1.5"/>'
        )

    def diamond(self, x, y, angle_deg, size=13, filled=True):
        """关联末端的菱形（多对多/聚合）。"""
        a = math.radians(angle_deg)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -math.sin(a), math.cos(a)
        p1 = (x, y)
        p2 = (x + size * dx + size * 0.55 * px, y + size * dy + size * 0.55 * py)
        p3 = (x + 2 * size * dx, y + 2 * size * dy)
        p4 = (x + size * dx - size * 0.55 * px, y + size * dy - size * 0.55 * py)
        fill = INK if filled else "#ffffff"
        self.add(
            f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} '
            f'{p3[0]:.1f},{p3[1]:.1f} {p4[0]:.1f},{p4[1]:.1f}" fill="{fill}" stroke="{LINE}"/>'
        )

    def actor(self, cx, cy, label, label_size=16):
        """UML 火柴人。cy 为头部中心，人物整体高约 90px。"""
        head_r = 12
        self.add(
            f'<circle cx="{cx}" cy="{cy}" r="{head_r}" fill="#ffffff" stroke="{LINE}" '
            f'stroke-width="1.8"/>'
        )
        # 身体
        self.line(cx, cy + head_r, cx, cy + head_r + 34, width=1.8)
        # 手臂
        self.line(cx - 20, cy + head_r + 12, cx + 20, cy + head_r + 12, width=1.8)
        # 腿
        self.line(cx, cy + head_r + 34, cx - 15, cy + head_r + 60, width=1.8)
        self.line(cx, cy + head_r + 34, cx + 15, cy + head_r + 60, width=1.8)
        self.text(cx, cy + head_r + 84, label, size=label_size, weight="600")

    def render(self) -> str:
        return (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}">\n'
            f"<title>{self.title}</title>\n"
            f'<rect width="{self.width}" height="{self.height}" fill="#ffffff"/>\n'
            + "\n".join(self.items)
            + "\n</svg>\n"
        )

    def save(self, filename: str) -> None:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUT_DIR / filename
        path.write_text(self.render(), encoding="utf-8")
        print("生成", path)


def ellipse_edge(cx, cy, rx, ry, target_x, target_y):
    """求椭圆边界上朝向目标点的坐标，用于把连线画到椭圆边缘。"""
    dx, dy = target_x - cx, target_y - cy
    denom = math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2) or 1
    return cx + dx / denom, cy + dy / denom


# ---------------------------------------------------------------- 用例图
def build_usecase() -> None:
    c = Canvas(1400, 960, "图书借阅管理系统 用例图")
    c.text(700, 36, "图书借阅管理系统 · 用例图（裴杞涵 2024214392）", size=20, weight="700")

    # 系统边界
    c.rect(320, 66, 800, 700, fill="#fcfdff", stroke=MUTED, rx=6, width=1.6)
    c.text(340, 96, "图书借阅管理系统", size=17, anchor="start", weight="700", color=ACCENT)

    rx, ry = 112, 32
    reader_ucs = [("登录 / 注册", 152), ("检索图书", 262), ("提交借阅申请", 372),
                  ("续借", 482), ("缴纳逾期罚款", 592)]
    librarian_ucs = [("审批借阅申请", 152), ("办理还书", 262), ("维护图书信息", 372),
                     ("查看借阅统计", 482), ("查看逾期清单", 592)]

    for label, y in reader_ucs:
        c.ellipse(470, y, rx, ry)
        c.text(470, y + 6, label, size=15)
    for label, y in librarian_ucs:
        c.ellipse(990, y, rx, ry)
        c.text(990, y + 6, label, size=15)

    # 中间的被包含用例
    c.ellipse(730, 372, rx, ry, fill="#f6f0ff", stroke="#7c4ddb")
    c.text(730, 378, "校验借阅资格", size=15)
    c.ellipse(730, 592, rx, ry, fill="#f6f0ff", stroke="#7c4ddb")
    c.text(730, 598, "计算逾期罚款", size=15)

    # 参与者（全部放在系统边界之外）
    c.actor(200, 330, "读者")
    c.actor(1250, 300, "图书管理员")
    c.actor(1150, 790, "系统定时任务")

    # 参与者与用例的关联（普通实线）
    for _, y in reader_ucs:
        ex, ey = ellipse_edge(470, y, rx, ry, 200, 400)
        c.line(200, 400, ex, ey, width=1.4)
    for _, y in librarian_ucs:
        ex, ey = ellipse_edge(990, y, rx, ry, 1245, 360)
        c.line(1245, 360, ex, ey, width=1.4)
    ex, ey = ellipse_edge(990, 592, rx, ry, 1150, 780)
    c.line(1150, 780, ex, ey, width=1.4)

    # <<include>> / <<extend>>（虚线 + 空心箭头 + 构造型标注）
    def relation(src_cx, src_cy, dst_cx, dst_cy, kind, label_dx=0, label_dy=0, label=None):
        sx, sy = ellipse_edge(src_cx, src_cy, rx, ry, dst_cx, dst_cy)
        dx, dy = ellipse_edge(dst_cx, dst_cy, rx, ry, src_cx, src_cy)
        c.arrow(sx, sy, dx, dy, dash="7,5", head="open", color="#7c4ddb", width=1.4)
        if label is not None:
            mx, my = label
        else:
            mx, my = (sx + dx) / 2 + label_dx, (sy + dy) / 2 + label_dy
        c.text(mx, my, f"«{kind}»", size=12, color="#7c4ddb", style="italic")

    relation(470, 372, 730, 372, "include", label=(600, 320))   # 提交借阅申请 → 校验借阅资格
    relation(470, 482, 730, 372, "include", -6, 18)   # 续借 → 校验借阅资格
    relation(990, 152, 730, 372, "include", 10, -14)  # 审批借阅申请 → 校验借阅资格
    relation(990, 262, 730, 592, "include", 16, -10)  # 办理还书 → 计算逾期罚款
    relation(990, 592, 730, 592, "include", label=(852, 546))   # 查看逾期清单 → 计算逾期罚款
    relation(470, 592, 730, 592, "extend", label=(600, 640))    # 缴纳逾期罚款 extend 计算逾期罚款

    # 图例
    c.text(340, 820, "说明：虚线箭头 «include» 表示被包含的公共用例，«extend» 表示可选扩展行为。",
           size=13, anchor="start", color=MUTED)
    c.save("01_用例图.svg")


# ---------------------------------------------------------------- 类图
BOX_W = 300


def class_box(c: Canvas, x, y, name, stereotype, attrs, methods, abstract=False):
    header = 34
    row = 20
    attr_h = len(attrs) * row + 10
    method_h = len(methods) * row + 14 if methods else 0
    height = header + attr_h + method_h

    c.rect(x, y, BOX_W, height, fill=FILL_CLASS, stroke=LINE, rx=3)
    c.rect(x, y, BOX_W, header, fill=FILL_HEAD, stroke=LINE, rx=3)
    c.rect(x, y + header - 6, BOX_W, 6, fill=FILL_HEAD, stroke="none")
    c.line(x, y + header, x + BOX_W, y + header, width=1.2)

    label = f"{name}" if not abstract else f"{name}"
    c.text(x + BOX_W / 2, y + 23, label, size=15, weight="700",
           style="italic" if abstract else "normal")
    if stereotype:
        c.text(x + BOX_W / 2, y - 8, f"«{stereotype}»", size=12, color=MUTED, style="italic")

    cursor = y + header + 8
    for item in attrs:
        c.text(x + 12, cursor + 6, item, size=13, anchor="start")
        cursor += row
    if not methods:
        return height
    cursor += 4
    c.line(x, cursor, x + BOX_W, cursor, width=1)
    cursor += 8
    for item in methods:
        c.text(x + 12, cursor + 6, item, size=13, anchor="start")
        cursor += row
    return height


def build_class() -> None:
    c = Canvas(1300, 1000, "图书借阅管理系统 类图")
    c.text(650, 36, "图书借阅管理系统 · 类图（裴杞涵 2024214392）", size=20, weight="700")

    class_box(
        c, 380, 70, "User", "abstract",
        ["+int id", "+String username", "+String password_hash", "+String real_name",
         "+String email", "+String role", "+DateTime created_at"],
        ["+set_password(raw_password)", "+check_password(raw_password): bool",
         "+is_librarian: bool"],
        abstract=True,
    )
    class_box(
        c, 200, 420, "Reader", None,
        ["+String student_no", "+String class_name"], [],
    )
    class_box(
        c, 580, 420, "Librarian", None,
        ["+String employee_no"], [],
    )
    class_box(
        c, 380, 640, "BorrowRecord", None,
        ["+int id", "+String status", "+DateTime apply_date", "+Date borrow_date",
         "+Date due_date", "+Date return_date", "+int renew_count", "+float fine"],
        ["+days_overdue(): int", "+calc_fine(per_day): float"],
    )
    class_box(
        c, 940, 80, "Category", None,
        ["+int id", "+String name", "+String description"], [],
    )
    class_box(
        c, 940, 270, "Book", None,
        ["+int id", "+String isbn", "+String title", "+String author", "+String publisher",
         "+int total_copies", "+int available_copies", "+String location", "+String summary"],
        ["+is_available: bool", "+borrowed_copies: int"],
    )

    # 继承：Reader、Librarian → User（空心三角指向父类）
    c.line(350, 420, 470, 330, width=1.5)
    c.hollow_triangle(470, 330, -130)
    c.text(370, 392, "继承", size=13, color=MUTED)

    c.line(730, 420, 620, 330, width=1.5)
    c.hollow_triangle(620, 330, -50)
    c.text(706, 392, "继承", size=13, color=MUTED)

    # User 1 — 0..* BorrowRecord（借阅）
    c.line(530, 330, 530, 640, width=1.5)
    c.text(542, 350, "1", size=12, anchor="start", color=MUTED)
    c.text(542, 628, "0..*", size=12, anchor="start", color=MUTED)
    c.text(536, 492, "借阅", size=13, anchor="start", color=ACCENT)

    # Category 1 — 0..* Book（包含）
    c.line(1090, 200, 1090, 270, width=1.5)
    c.text(1098, 220, "1", size=12, anchor="start", color=MUTED)
    c.text(1098, 262, "0..*", size=12, anchor="start", color=MUTED)
    c.text(1082, 232, "包含", size=13, anchor="end", color=ACCENT)

    # Book 1 — 0..* BorrowRecord（被借）
    c.line(940, 500, 700, 720, width=1.5)
    c.text(924, 512, "1", size=12, anchor="end", color=MUTED)
    c.text(710, 736, "0..*", size=12, anchor="start", color=MUTED)
    c.text(846, 596, "被借", size=13, color=ACCENT)

    c.text(40, 950, "说明：User 为抽象基类，Reader/Librarian 单表继承；"
                    "BorrowRecord 是 Reader 与 Book 多对多的关联实体。",
           size=13, anchor="start", color=MUTED)
    c.save("02_类图.svg")


# ---------------------------------------------------------------- 状态图
def state_box(c: Canvas, cx, cy, label, w=190, h=64, fill=FILL_STATE):
    c.rect(cx - w / 2, cy - h / 2, w, h, fill=fill, stroke=LINE, rx=16, width=1.6)
    c.text(cx, cy + 6, label, size=16, weight="600")
    return (cx - w / 2, cy - h / 2, w, h)


def build_state() -> None:
    c = Canvas(1320, 980, "借阅单状态图")
    c.text(660, 36, "借阅单（BorrowRecord）状态图（裴杞涵 2024214392）", size=20, weight="700")

    pending = (230, 220)
    borrowed = (600, 220)
    overdue = (980, 220)
    cancelled = (230, 560)
    returned = (600, 560)
    final = (600, 780)

    state_box(c, *pending, "待审批", fill="#fff8e6")
    state_box(c, *borrowed, "借出中", fill="#eef2ff")
    state_box(c, *overdue, "逾期", fill="#fdecec")
    state_box(c, *cancelled, "已取消", fill="#f1f3f6")
    state_box(c, *returned, "已归还", fill="#eaf7ee")

    # 初始伪状态
    c.circle(120, pending[1], 11)
    c.arrow(131, pending[1], pending[0] - 95, pending[1], head="solid")
    c.text(126, pending[1] - 46, "读者提交借阅申请", size=13, anchor="start", color=MUTED)

    # 待审批 → 借出中
    c.arrow(pending[0] + 95, pending[1], borrowed[0] - 95, borrowed[1], head="solid")
    c.text((pending[0] + borrowed[0]) / 2, pending[1] - 20, "馆员审批通过", size=13, color=MUTED)
    c.text((pending[0] + borrowed[0]) / 2, pending[1] - 4, "（库存 −1，登记应还日期）", size=12, color=MUTED)

    # 待审批 → 已取消
    c.arrow(pending[0], pending[1] + 32, cancelled[0], cancelled[1] - 32, head="solid")
    c.text(pending[0] + 10, 400, "读者取消 / 馆员驳回", size=13, anchor="start", color=MUTED)

    # 借出中自转移（续借）
    c.add(
        f'<path d="M {borrowed[0]-45} {borrowed[1]-32} C {borrowed[0]-70} {borrowed[1]-100}, '
        f'{borrowed[0]+70} {borrowed[1]-100}, {borrowed[0]+45} {borrowed[1]-32}" '
        f'fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    )
    c.add(
        f'<polygon points="{borrowed[0]+45},{borrowed[1]-32} '
        f'{borrowed[0]+56},{borrowed[1]-52} {borrowed[0]+34},{borrowed[1]-50}" fill="{LINE}"/>'
    )
    c.text(borrowed[0], borrowed[1] - 84, "续借", size=13, color=MUTED)
    c.text(borrowed[0], borrowed[1] - 68, "（应还日期 +30 天，限 1 次）", size=12, color=MUTED)

    # 借出中 → 逾期
    c.arrow(borrowed[0] + 95, borrowed[1], overdue[0] - 95, overdue[1], head="solid")
    c.text((borrowed[0] + overdue[0]) / 2, borrowed[1] - 20, "超过应还日期", size=13, color=MUTED)
    c.text((borrowed[0] + overdue[0]) / 2, borrowed[1] - 4, "（系统扫描标记）", size=12, color=MUTED)

    # 逾期自转移（罚款累计）
    c.add(
        f'<path d="M {overdue[0]+95} {overdue[1]-12} C {overdue[0]+160} {overdue[1]-90}, '
        f'{overdue[0]+160} {overdue[1]+40}, {overdue[0]+95} {overdue[1]+12}" '
        f'fill="none" stroke="{LINE}" stroke-width="1.5"/>'
    )
    c.add(
        f'<polygon points="{overdue[0]+95},{overdue[1]+12} {overdue[0]+112},{overdue[1]+2} '
        f'{overdue[0]+96},{overdue[1]-10}" fill="{LINE}"/>'
    )
    c.text(overdue[0] + 170, overdue[1] + 10, "每逾期一天", size=13, anchor="start", color=MUTED)
    c.text(overdue[0] + 170, overdue[1] + 28, "罚款 +0.5 元", size=12, anchor="start", color=MUTED)

    # 借出中 → 已归还
    c.arrow(borrowed[0] - 20, borrowed[1] + 32, returned[0] - 20, returned[1] - 32, head="solid")
    c.text(borrowed[0] - 46, 400, "按期还书（库存 +1）", size=13, anchor="end", color=MUTED)

    # 逾期 → 已归还
    c.arrow(overdue[0] - 40, overdue[1] + 32, returned[0] + 95, returned[1] - 18, head="solid")
    c.text(880, 400, "逾期还书", size=13, anchor="start", color=MUTED)
    c.text(880, 416, "（库存 +1，结算罚款）", size=12, anchor="start", color=MUTED)

    # 已归还 → 结束
    c.arrow(returned[0], returned[1] + 32, final[0], final[1] - 26, head="solid")
    c.text(returned[0] + 12, 700, "记录归还日期与罚款后归档", size=13, anchor="start", color=MUTED)

    # 已取消 → 结束（折线）
    c.polyline([(cancelled[0], cancelled[1] + 32), (cancelled[0], final[1] + 12),
                (final[0] - 60, final[1] + 12)], width=1.5)
    c.arrow(final[0] - 60, final[1] + 12, final[0] - 26, final[1] + 12, head="solid")

    # 结束伪状态
    c.add(
        f'<circle cx="{final[0]}" cy="{final[1]}" r="24" fill="#ffffff" stroke="{LINE}" '
        f'stroke-width="1.6"/>'
    )
    c.circle(final[0], final[1], 15, fill=INK)

    c.text(40, 900, "说明：状态迁移由服务层 borrow_service.py 触发，"
                    "逾期状态由 refresh_overdue() 在读者/馆员访问时自动扫描更新。",
           size=13, anchor="start", color=MUTED)
    c.save("03_状态图.svg")


if __name__ == "__main__":
    build_usecase()
    build_class()
    build_state()
