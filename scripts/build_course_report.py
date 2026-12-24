"""Create the editable course report DOCX from the repository Markdown source.

Install python-docx and Pillow, then run this module from the repository root.
Finalize the automatic TOC and the PDF with export_course_report.ps1 on Windows.
"""
import argparse
from pathlib import Path
import re
from urllib.parse import quote

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

REPO = "https://github.com/1531275384-code/heritage-digital-archive-system/blob/main/"
PAGE_WIDTH = 16
LINK = re.compile(r"\[([^\[\]]+)\]\(([^)]+)\)")
IMAGE = re.compile(r"!\[(.+)\]\(([^)]+)\)")
TOKEN = re.compile(r"\\[A-Za-z]+|\\.|[^\s]")
OPERATORS = {r"\ln":"ln",r"\log":"log",r"\cdot":"⋅",r"\,":" ",r"\quad":"  ",
             r"\qquad":"    ",r"\|":"‖",">":">","+":"+","-":"−","=":"=","@":"@"}


def element(tag, children=(), attributes=None):
    node = OxmlElement(tag)
    for child in children:
        node.append(child)
    for name, value in (attributes or {}).items():
        node.set(qn(name), str(value))
    return node


def east_asian(properties, name, latin=None):
    fonts = properties.find(qn("w:rFonts"))
    if fonts is None:
        fonts = element("w:rFonts")
        properties.insert(0, fonts)
    for key in list(fonts.attrib):
        if "Theme" in key or "theme" in key:
            del fonts.attrib[key]
    fonts.set(qn("w:eastAsia"), name)
    if latin:
        fonts.set(qn("w:ascii"), latin)
        fonts.set(qn("w:hAnsi"), latin)


def style_font(style, east, latin, size, *, bold=False):
    style.font.name = latin
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor.from_string("141414")
    east_asian(style.element.get_or_add_rPr(), east, latin)


def add_style(doc, label, east, latin, size, spacing, **kwargs):
    style = doc.styles.add_style(label, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = doc.styles["Normal"]
    style_font(style, east, latin, size, **kwargs)
    fmt = style.paragraph_format
    fmt.first_line_indent = Pt(0)
    fmt.line_spacing = spacing
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    return style


def setup():
    doc = Document()
    page = doc.sections[0]
    page.page_height, page.page_width = Cm(29.7), Cm(21)
    page.top_margin = Cm(2.45)
    page.bottom_margin = Cm(2.4)
    page.left_margin = page.right_margin = Cm(2.5)
    page.header_distance, page.footer_distance = Cm(1.25), Cm(1.15)
    page.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    style_font(normal, "宋体", "Times New Roman", 12)
    fmt = normal.paragraph_format
    fmt.line_spacing, fmt.first_line_indent = 1.5, Pt(24)
    fmt.space_after = Pt(5)
    fmt.widow_control = True
    for name, size, level in (("Heading 1",18,0),("Heading 2",14,1)):
        style = doc.styles[name]
        style_font(style,"黑体","Arial",size,bold=True)
        fmt = style.paragraph_format
        fmt.first_line_indent = Pt(0)
        fmt.space_before = Pt(14 if level else 0)
        fmt.space_after = Pt(8)
        fmt.line_spacing = 1.3
        fmt.keep_with_next = True
        fmt.page_break_before = not level
        if not level:
            fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title=doc.styles["Title"]
    style_font(title,"黑体","Arial",24,bold=True)
    title.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.first_line_indent = Pt(0)
    title.paragraph_format.line_spacing = 1.4
    for border in title.element.xpath("./w:pPr/w:pBdr"):
        border.getparent().remove(border)
    cover = add_style(doc,"Cover label","宋体","Times New Roman",15,1.6)
    cover.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_style(doc,"Report caption","宋体","Times New Roman",10.5,1.2)
    add_style(doc,"Report cell","宋体","Times New Roman",10,1.22)
    add_style(doc,"Report code","宋体","Consolas",9.5,1.18)
    ref = add_style(doc,"Reference entry","宋体","Times New Roman",11,1.4)
    ref.paragraph_format.left_indent = Pt(27)
    ref.paragraph_format.first_line_indent = Pt(-27)
    ref.paragraph_format.space_after = Pt(6)
    for level in (1,2):
        style = add_style(doc,"toc "+str(level),"宋体","Times New Roman",11,1.15,bold=level==1)
        fmt=style.paragraph_format
        fmt.left_indent = Pt(0 if level==1 else 16)
        fmt.space_after = Pt(3)
        fmt.keep_with_next = level==1
    field = element("w:fldSimple",attributes={"w:instr":"PAGE"})
    footer=page.footer.paragraphs[0]
    footer.paragraph_format.first_line_indent = Pt(0)
    footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    footer._p.append(field)
    return doc


def add_inline(p, text, source):
    end = 0

    def runs(value):
        for i, chunk in enumerate(value.split("`")):
            if not chunk:
                continue
            run=p.add_run(chunk.replace("**",""))
            if i % 2:
                run.font.name="Consolas"
                run.font.size=Pt(10.5)

    for match in LINK.finditer(text):
        runs(text[end:match.start()])
        label,target=match.groups()
        if not re.match(r"https?://",target):
            path, sep, fragment = target.partition("#")
            if path:
                file=(source.parent/path).resolve().relative_to(Path.cwd().resolve())
                target=REPO+quote(file.as_posix())+(sep+quote(fragment) if sep else "")
            else:
                target="#"+fragment
        rid=p.part.relate_to(target,RELATIONSHIP_TYPE.HYPERLINK,is_external=True)
        txt=element("w:t")
        txt.text=label
        color=element("w:color",attributes={"w:val":"184A70"})
        p._p.append(element("w:hyperlink",[element("w:r",[element("w:rPr",[color]),txt])],{"r:id":rid}))
        end=match.end()
    runs(text[end:])


def math_run(text, upright=False):
    node=element("m:t")
    node.text=text
    node.set("{http://www.w3.org/XML/1998/namespace}space","preserve")
    fmt=[element("m:sty",attributes={"m:val":"p"})] if upright else []
    return element("m:r",[element("m:rPr",fmt),node])


class Formula:
    """Translate the report's compact LaTeX subset to native Word equations."""
    def __init__(self, source):
        self.tokens=TOKEN.findall(source)
        self.pos=0

    def take(self):
        item=self.tokens[self.pos]
        self.pos+=1
        return item

    def peek(self):
        return self.tokens[self.pos] if self.pos<len(self.tokens) else None

    def argument(self):
        if self.peek()=="{":
            self.take()
            nodes=self.series()
            if self.take()!="}":
                raise ValueError("unclosed formula group")
            return nodes
        return self.atom()

    def atom(self):
        token=self.take()
        if token==r"\frac":
            num=self.argument()
            den=self.argument()
            return [element("m:f",[element("m:num",num),element("m:den",den)])]
        if token==r"\mathrm":
            if self.take()!="{":
                raise ValueError("expected math text group")
            items=[]
            while self.peek()!="}":
                items.append(self.take())
            self.take()
            return [math_run("".join(items),True)]
        if token==r"\sum":
            sub,sup=self.scripts()
            return [element("m:nary",[
                element("m:naryPr",[
                    element("m:chr",attributes={"m:val":"∑"}),
                    element("m:limLoc",attributes={"m:val":"undOvr"}),
                    element("m:subHide",attributes={"m:val":"off" if sub else "on"}),
                    element("m:supHide",attributes={"m:val":"off" if sup else "on"})
                ]),
                element("m:sub",sub),element("m:sup",sup),
                element("m:e",[math_run(" ",True)])
            ])]
        if token in OPERATORS:
            return [math_run(OPERATORS[token],True)]
        return [math_run(token,token in "()[]{}0123456789,:")]

    def scripts(self):
        scripts={}
        while self.peek() in ("_","^"):
            kind=self.take()
            scripts[kind]=self.argument()
        return scripts.get("_",[]),scripts.get("^",[])

    def series(self):
        result=[]
        while self.peek() is not None and self.peek()!="}":
            value=self.argument()
            sub,sup=self.scripts()
            if sub or sup:
                name="m:sSubSup" if sub and sup else "m:sSub" if sub else "m:sSup"
                children=[element("m:e",value)]
                if sub:
                    children.append(element("m:sub",sub))
                if sup:
                    children.append(element("m:sup",sup))
                value=[element(name,children)]
            result.extend(value)
        return result


def add_equation(doc, source):
    p=doc.add_paragraph()
    p.paragraph_format.first_line_indent=Pt(0)
    p.paragraph_format.space_after=Pt(6)
    p.paragraph_format.space_before=Pt(4)
    p.paragraph_format.line_spacing=1.28
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    formula=Formula(source)
    p._p.append(element("m:oMath",formula.series()))
    if formula.peek() is not None:
        raise ValueError(source)


COLUMN_WIDTHS = {
    "问题":[2.85,5.1,8.05],"账号角色":[3.35,6.15,6.5],"案例":[3.8,5.2,7],
    "模块":[3,6.5,6.5],"数据形态":[2.5,5.2,8.3],"关系与候选码":[4.3,5.3,6.4],
    "样本":[4,3.5,3.3,5.2],"核心关系":[6.3,3.23,3.23,3.24],"算法":[3,6.5,6.5],
    "方法":[3.6,2,2,2,2.4,2,2],"测试意图（每类 6 条）":[5,3.67,3.67,3.66],
    "SQL 操作":[4,4,4,4],"规模#业务行":[2,2,2,2,2,2,2,2],"规模#节点":[2.3,2,2,2.3,2.5,2.45,2.45],
    "规模#客户端":[2.8,2.1,2.5,2.5,2.5,3.6],"规模#峰值工作集 MiB（最小 / 中位 / 最大）":[2.1,5.1,4.4,4.4],
    "验证项目":[4.9,3.9,7.2],"关系":[5.15,10.85],"引用方":[5.1,10.9],"课程":[3.6,5,7.4]
}


def add_table(doc, rows, source):
    headers=rows[0]
    widths=COLUMN_WIDTHS.get("#".join(headers[:2]),COLUMN_WIDTHS.get(headers[0]))
    if not widths:
        widths=[4.7,11.3] if len(headers)==2 else [PAGE_WIDTH/len(headers)]*len(headers)
    table=doc.add_table(rows=0,cols=len(headers))
    table.style="Table Grid"
    table.autofit=False
    for column,width in zip(table.columns,widths,strict=True):
        column.width=Cm(width)
    borders=element("w:tblBorders",[element("w:"+tag,attributes={"w:val":"single","w:sz":"4","w:color":"AAB2BA"})
                                   for tag in ("top","bottom","left","right","insideH","insideV")])
    table._tbl.tblPr.append(borders)
    table._tbl.tblPr.append(element("w:tblCellMar",[element(f"w:{tag}",attributes={"w:w":val,"w:type":"dxa"})
                                                   for tag,val in (("top",62),("bottom",62),("left",95),("right",95))]))
    for index,values in enumerate(rows):
        row=table.add_row()
        props=row._tr.get_or_add_trPr()
        props.append(element("w:cantSplit"))
        if index==0:
            props.append(element("w:tblHeader"))
        for cell,text,width in zip(row.cells,values,widths,strict=True):
            cell.width=Cm(width)
            p=cell.paragraphs[0]
            p.style=doc.styles["Report cell"]
            p.paragraph_format.keep_with_next=(index==0 or (len(rows)<=10 and index<len(rows)-1))
            add_inline(p,text,source)
            if index==0:
                cell._tc.get_or_add_tcPr().append(element("w:shd",attributes={"w:fill":"EDF1F4"}))
                for run in p.runs:
                    run.bold=True
            elif re.fullmatch(r"[\d,.% /]+",text):
                p.alignment=WD_ALIGN_PARAGRAPH.RIGHT


def add_figure(doc, caption, path):
    with Image.open(path) as figure:
        x,y=figure.size
    available_height = 9.4 if path.parent.name == "stage4" else 10.8 if path.name != "erd_v6.png" else 15.7
    width=min(PAGE_WIDTH, available_height*x/y)
    p=doc.add_paragraph()
    p.paragraph_format.first_line_indent=Pt(0)
    p.paragraph_format.space_before=Pt(6)
    p.paragraph_format.space_after=Pt(4)
    p.paragraph_format.keep_with_next=True
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    shape=p.add_run().add_picture(str(path),width=Cm(width))
    shape._inline.docPr.set("descr",caption)
    label=doc.add_paragraph(caption,"Report caption")
    label.paragraph_format.space_after=Pt(10)
    label.alignment=WD_ALIGN_PARAGRAPH.CENTER


def add_toc(doc):
    p=doc.add_paragraph()
    fmt=p.paragraph_format
    fmt.first_line_indent=Pt(0)
    fmt.line_spacing=Pt(1)
    fmt.space_after=Pt(0)
    for tag,data in (("begin",None),(None,' TOC \\o "1-2" \\h \\z \\u '),("separate",None),(None,""),("end",None)):
        if tag:
            node=element("w:fldChar",attributes={"w:fldCharType":tag})
        else:
            node=element("w:instrText" if data else "w:t")
            node.text=data
            node.set("{http://www.w3.org/XML/1998/namespace}space","preserve")
        p._p.append(element("w:r",[node]))


def read_blocks(doc, source):
    text=source.read_text(encoding="utf8")
    cover,body=text.split('## 中文摘要',1)
    title=cover.splitlines()[0][2:]
    doc.core_properties.title=title
    doc.core_properties.subject="关系数据库本科综合课程设计"
    doc.core_properties.author=""
    doc.core_properties.last_modified_by=""
    label=doc.add_paragraph("本科课程设计报告","Cover label")
    label.paragraph_format.space_before=Pt(68)
    label.paragraph_format.space_after=Pt(32)
    title_p=doc.add_paragraph(title.replace("检索、数据","检索、\n数据",1),"Title")
    title_p.paragraph_format.space_after=Pt(54)
    for line in cover.splitlines():
        if line.startswith("| ") and "封面信息" not in line and "---" not in line:
            label,value=[item.strip() for item in line.strip("|").split("|")]
            entry=doc.add_paragraph(label+"　"+value,"Cover label")
            entry.paragraph_format.space_after=Pt(8)
    lines=iter(("## 中文摘要"+body).splitlines())
    break_before_heading = False
    for line in lines:
        if not line or line.startswith("<a id="):
            continue
        if line == "<!-- report:page-break-before-heading -->":
            break_before_heading = True
        elif line=="<!-- toc:start -->":
            for entry in lines:
                if entry=="<!-- toc:end -->":
                    break
            add_toc(doc)
        elif line.startswith("## "):
            if line in ("## 目录","## 中文摘要","## Abstract"):
                p=doc.add_paragraph(line[3:])
                p.style=doc.styles["Normal"]
                p.paragraph_format.page_break_before=True
                p.paragraph_format.keep_with_next=True
                p.paragraph_format.first_line_indent=Pt(0)
                p.paragraph_format.space_after=Pt(18)
                p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                run=p.runs[0]
                run.bold=True
                run.font.name="Arial"
                run.font.size=Pt(18)
                east_asian(run._element.get_or_add_rPr(),"黑体","Arial")
            else:
                heading=doc.add_heading(line[3:],1)
                if line.startswith("## 第一章"):
                    # The updated TOC field already consumes the preceding page.
                    heading.paragraph_format.page_break_before=False
        elif line.startswith("### "):
            heading = doc.add_heading(line[4:], 2)
            if break_before_heading:
                heading.paragraph_format.page_break_before = True
                break_before_heading = False
        elif line.startswith("```"):
            code=[]
            for entry in lines:
                if entry.startswith("```"):
                    break
                code.append(entry)
            for index,entry in enumerate(code):
                p=doc.add_paragraph(entry,"Report code")
                p.paragraph_format.keep_with_next=index<len(code)-1
                p.paragraph_format.left_indent=Cm(.35)
                p.paragraph_format.space_before=Pt(2 if index==0 else 0)
                p.paragraph_format.space_after=Pt(7 if index==len(code)-1 else 0)
        elif line=="$$":
            formula=[]
            for entry in lines:
                if entry=="$$":
                    break
                formula.append(entry)
            add_equation(doc," ".join(formula))
        elif line.startswith("|"):
            records=[line]
            for entry in lines:
                if not entry:
                    break
                records.append(entry)
            rows=[[value.strip() for value in rec.strip("|").split("|")] for rec in records]
            del rows[1]
            add_table(doc,rows,source)
        elif line.startswith("!["):
            caption,path=IMAGE.fullmatch(line).groups()
            add_figure(doc,caption,source.parent/path)
        elif re.match(r"^表 [\dA-D]+-\d+　",line):
            p=doc.add_paragraph(line,"Report caption")
            p.paragraph_format.keep_with_next=True
            p.paragraph_format.space_before=Pt(9)
            p.paragraph_format.space_after=Pt(4)
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        else:
            p=doc.add_paragraph(style="Reference entry" if re.match(r"^［\d+］",line) else "Normal")
            add_inline(p,line,source)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source",type=Path,default=Path("docs/course_design_report.md"))
    cli.add_argument("--output",type=Path,default=Path("docs/course_design_report.docx"))
    args=cli.parse_args()
    doc=setup()
    read_blocks(doc,args.source)
    doc.save(args.output)


if __name__=="__main__":
    main()
