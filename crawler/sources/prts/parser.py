"""解析规程赛季的四个 PRTS 报告，不访问网络或文件系统。"""

import re
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup, Tag

BASE = "https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/"
URLS = {
    "covenants": BASE + "盟约报告",
    "operators": BASE + "干员数据库",
    "equipment": BASE + "装备数据库",
    "strategies": BASE + "策略报告",
}
TIERS = {f"{n}阶干员": i for i, n in enumerate("ⅠⅡⅢⅣⅤⅥ", 1)}
COVENANTS = {"核心盟约": "core", "附加盟约": "secondary"}
STRATEGIES = {"泛用型策略": "general", "盟约型策略": "covenant"}


def tables(html: bytes, groups: dict):
    root = BeautifulSoup(html, "lxml", from_encoding="utf-8").select_one("#mw-content-text")
    if root is None:
        raise ValueError("未找到 PRTS 正文")
    for hidden in root.select(".mc-tooltips [data-append-to], script, style"):
        hidden.decompose()
    for br in root.find_all("br"):
        br.replace_with("\n")
    found = set()
    for table in root.select("table.wikitable"):
        if table.find_parent("table"):
            continue  # 盟约内嵌的所属干员表不单独解析
        heading = table.find_previous("h3")
        group = heading.get("id") if heading else None
        if group not in groups:
            raise ValueError(f"无法识别报告分组：{group}")
        found.add(group)
        rows = [tr for tr in table.find_all("tr") if tr.find_parent("table") is table]
        yield groups[group], [tr.find_all("td", recursive=False) for tr in rows]
    if missing := groups.keys() - found:
        raise ValueError(f"缺少分组：{sorted(missing)}")


def clean(node: Tag) -> str:
    return "\n".join(line.strip() for line in node.get_text().splitlines() if line.strip())


def split_text(node: Tag, selector: str) -> tuple[str, str | None]:
    marker = node.select_one(selector)
    if marker:
        marker.replace_with("\uE000")
    first, _, rest = clean(node).partition("\uE000")
    return first.strip(), rest.strip() or None


def image_url(node: Tag, selector: str = "img") -> str:
    img = node.select_one(selector)
    if not img or not img.get("src"):
        raise ValueError(f"缺少图片 {selector}：{clean(node)[:40]}")
    return urljoin(BASE, img["src"])


class Report:
    def __init__(self):
        self.records = {key: [] for key in URLS}
        self.records["operator_covenants"] = []
        self.icons: dict[str, str] = {}

    def icon(self, folder: str, name: str, url: str) -> str:
        if not name or re.search(r'[/\\:*?"<>|\x00-\x1f]', name):
            raise ValueError(f"无效图标名称：{name!r}")
        path = f"{folder}/{name}.png"
        if self.icons.setdefault(path, url) != url:
            raise ValueError(f"同名图标来源冲突：{path}")
        return path

    def add(self, kind: str, name: str, url: str, **fields):
        if any(row["name"] == name for row in self.records[kind]):
            raise ValueError(f"{kind} 名称重复：{name}")
        self.records[kind].append({
            "name": name,
            "source_url": URLS[kind],
            "icon_path": self.icon(kind, name, url),
            **fields,
        })

    def operators(self, html: bytes):
        for tier, rows in tables(html, TIERS):
            count = 0
            for cells in rows:
                if not cells or clean(cells[0]) == "预设/原型干员":
                    continue
                portrait, membership, trait = cells
                # 只读第一张干员头像所在的链接，忽略原型、稀有度和精英化角标。
                link = portrait.select_one("a[title]")
                if not link:
                    raise ValueError(f"{tier} 阶干员缺少名称")
                name = link["title"].strip()
                filename = unquote(urlsplit(image_url(link, "img#typeicon")).path)
                profession = re.search(r"职业_([^/]+?)\.png$", filename)
                label = trait.find("div")
                if not profession or not label:
                    raise ValueError(f"{name} 缺少职业或特质类型")
                trait_type = clean(label)
                trait_icon = self.icon("traits", trait_type, image_url(label))
                label.decompose()
                base, enhanced = split_text(trait, ".mdi-arrow-right")
                members = clean(membership).split()
                if not base or not members or len(set(members)) != len(members):
                    raise ValueError(f"{name} 特质或盟约异常：{members}")
                self.add("operators", name, image_url(link, "img#charicon"),
                         profession=profession[1], tier=tier, trait_type=trait_type,
                         trait_icon_path=trait_icon, trait_description=base,
                         trait_enhanced=enhanced)
                for covenant in members:
                    self.records["operator_covenants"].append(
                        {"operator_name": name, "covenant_name": covenant}
                    )
                count += 1
            if not count:
                raise ValueError(f"{tier} 阶没有干员记录")

    def covenants(self, html: bytes):
        for order, (kind, rows) in enumerate(tables(html, COVENANTS), 1):
            header = rows[0][0]
            title = re.fullmatch(r"(.+?)\s*激活所需人数\s*(\d+)", clean(header), re.S)
            effect, extra = split_text(rows[1][0], "hr")
            if not title or not effect:
                raise ValueError(f"盟约格式异常：{clean(header)}")
            self.add("covenants", title[1].strip(), image_url(header),
                     type=kind, activation_count=int(title[2]), description=effect,
                     extra_description=extra, sort_order=order)

    def equipment(self, html: bytes):
        tiers = {f"{n}阶装备": i for i, n in enumerate("ⅠⅡⅢⅣⅤⅥ", 1)}
        for tier, rows in tables(html, tiers):
            title = rows[0][1]
            if not title.b or not clean(rows[0][0]).startswith(f"{'ⅠⅡⅢⅣⅤⅥ'[tier - 1]}阶"):
                raise ValueError(f"装备标题或等阶异常：{clean(title)}")
            name = clean(title.b)
            price, cell = rows[2]
            # 效果可能跨多个粗体和提示节点，先取出独立的斜体背景文案。
            description = clean(cell.i.extract()) if cell.i else None
            effect = clean(cell)
            if effect.startswith("【基础&进阶】"):
                basic = effect.removeprefix("【基础&进阶】").strip()
                advanced = None
            else:
                basic, _, advanced = effect.removeprefix("【基础】").partition("【进阶】")
                if not effect.startswith("【基础】") or not advanced.strip():
                    raise ValueError(f"装备效果格式异常：{name}")
                advanced = advanced.strip()
            if not basic.strip():
                raise ValueError(f"缺少装备效果：{name}")
            notes = [clean(tag) for tag in title.select("[data-trigger]")]
            for row in rows[3:]:
                for td in row:
                    for duplicate in td.select(".simple-collapse-toggle.mw-collapsed"):
                        duplicate.decompose()
                    notes.append(clean(td))
            self.add("equipment", name, image_url(rows[1][0]), tier=tier,
                     price=int(clean(price)), base_effect=basic.strip(),
                     advanced_effect=advanced, description=description,
                     notes="\n".join(notes) or None)

    def strategies(self, html: bytes):
        for category, rows in tables(html, STRATEGIES):
            header = rows[0][0]
            title = re.fullmatch(r"(.+?)\s*初始生命值\s*(\d+)", clean(header), re.S)
            effect, unlock = split_text(rows[1][0], ".mdi-lock-open-variant")
            command = re.match(r"【([^】]+)】", effect)
            # 指令可能有局内解锁前提，不能把它当作策略本身的解锁条件。
            mode = re.search(r"(被动效果|点击使用|拖拽使用)(?:（消耗(\d+)）)?", effect)
            if not title or not command or not mode:
                raise ValueError(f"策略格式异常：{clean(header)}")
            notes = "\n".join(clean(cell) for row in rows[2:] for cell in row)
            self.add("strategies", title[1].strip(), image_url(header),
                     category=category, initial_hp=int(title[2]), command_name=command[1],
                     command_type=mode[1], command_cost=int(mode[2]) if mode[2] else None,
                     description=effect, unlock_condition=unlock, notes=notes or None)


def parse(pages: dict[str, bytes]) -> Report:
    report = Report()
    report.covenants(pages["covenants"])
    report.operators(pages["operators"])
    report.equipment(pages["equipment"])
    report.strategies(pages["strategies"])
    names = {row["name"] for row in report.records["covenants"]}
    for pair in report.records["operator_covenants"]:
        if pair["covenant_name"] not in names:
            raise ValueError(f"干员引用了未知盟约：{pair}")
    return report
