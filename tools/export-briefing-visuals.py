#!/usr/bin/env python3
"""Export the repository's restricted Mermaid flowcharts using Graphviz and Inkscape."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
import textwrap
from xml.etree import ElementTree as ET

IDENTIFIER = r"[A-Za-z][A-Za-z0-9_]*"
NODE = re.compile(rf'({IDENTIFIER})(?:\["([^"]+)"\]|\{{"([^"]+)"\}})?')
SUBGRAPH = re.compile(rf'subgraph ({IDENTIFIER})\["([^"]+)"\]')
EDGE = re.compile(rf'({NODE.pattern})\s*(-->|-\.->|~~~)\s*(?:\|([^|]+)\|\s*)?({NODE.pattern})')
STYLE = re.compile(rf'classDef ({IDENTIFIER}) fill:(#[0-9a-f]{{6}}),stroke:(#[0-9a-f]{{6}}),color:(#[0-9a-f]{{6}})')
CLASS = re.compile(rf'class ({IDENTIFIER}(?:,{IDENTIFIER})*) ({IDENTIFIER})')
DEFAULT = ("#f1f5f9", "#64748b", "#0f172a")
SVG_NAMESPACE = "http://www.w3.org/2000/svg"


@dataclass
class Node:
    label: str
    group: str | None = None
    decision: bool = False


def parse(source: Path):
    lines = [line.strip() for line in source.read_text(encoding="utf-8").splitlines()]
    lines = [line for line in lines if line and not line.startswith("%%")]
    if not lines or lines[0] not in {"flowchart TD", "flowchart LR"}:
        raise ValueError(f"{source}: expected a TD or LR Mermaid flowchart")
    nodes = {}
    edges = []
    groups = {}
    styles = {}
    classes = {}
    group = None

    def endpoint(token):
        name, box, diamond = NODE.fullmatch(token).groups()
        if box or diamond:
            nodes[name] = Node(box or diamond, group, diamond is not None)
        else:
            nodes.setdefault(name, Node(name))
        return name

    for line in lines[1:]:
        if match := SUBGRAPH.fullmatch(line):
            if group is not None:
                raise ValueError(f"{source}: nested groups are unsupported")
            group, title = match.groups()
            groups[group] = title
        elif line == "end" and group is not None:
            group = None
        elif match := STYLE.fullmatch(line):
            name, *colors = match.groups()
            styles[name] = tuple(colors)
        elif match := CLASS.fullmatch(line):
            names, style = match.groups()
            classes.update((name, style) for name in names.split(","))
        elif match := EDGE.fullmatch(line):
            edges.append((endpoint(match[1]), endpoint(match[7]), match[5], match[6] or ""))
        elif NODE.fullmatch(line):
            endpoint(line)
        else:
            raise ValueError(f"{source}: unsupported statement {line!r}")
    if group is not None or not nodes or not edges:
        raise ValueError(f"{source}: incomplete flowchart")
    if set(classes).difference(nodes) or set(classes.values()).difference(styles):
        raise ValueError(f"{source}: undefined class or node in class assignment")
    return lines[0].split()[-1], nodes, edges, groups, {
        name: styles.get(classes.get(name), DEFAULT) for name in nodes
    }


def wrap(text: str) -> str:
    return "\n".join(textwrap.wrap(text, 33, break_long_words=False, break_on_hyphens=False))


def dot_source(graph) -> str:
    direction, nodes, edges, groups, colors = graph

    def q(text):
        return json.dumps(text, ensure_ascii=False)

    def render_node(name, node):
        fill, stroke, text = colors[name]
        shape = "diamond" if node.decision else "box"
        return (f'{name} [id={q("node-" + name)} label={q(wrap(node.label))} shape={shape} '
                f'fillcolor="{fill}" color="{stroke}" fontcolor="{text}"];')

    lines = [
        "digraph Briefing {",
        f"graph [rankdir={'TB' if direction == 'TD' else 'LR'} newrank=true bgcolor=transparent pad=.18 ranksep=.48 nodesep=.28 "
        'fontname="DejaVu Sans" fontsize=12 fontcolor="#0f172a"];',
        'node [style="rounded,filled" fontname="DejaVu Sans" fontsize=12 margin=".17,.09" penwidth=1.2];',
        'edge [fontname="DejaVu Sans" fontsize=10 color="#475569" fontcolor="#334155" arrowsize=.7];',
    ]
    for group, title in groups.items():
        lines.extend((f"subgraph cluster_{group} {{",
                      f'label={q(title)} style="rounded,filled" fillcolor="#f8fafc" color="#94a3b8" margin=16;'))
        lines.extend(render_node(name, node) for name, node in nodes.items() if node.group == group)
        lines.append("}")
    lines.extend(render_node(name, node) for name, node in nodes.items() if node.group is None)
    for start, end, connector, label in edges:
        if connector == "~~~":
            lines.append(f'{{ rank=same; {start} -> {end} [style=invis]; }}')
        else:
            style = "dashed" if connector == "-.->" else "solid"
            lines.append(f'{start} -> {end} [style={style} label={q(label)}];')
    return "\n".join([*lines, "}"])


def drawio_file(path: Path, layout: dict, graph, mirror_x: bool) -> None:
    _, nodes, edges, groups, colors = graph
    _, _, width, height = map(float, layout["bb"].split(","))
    document = ET.Element("mxfile", host="app.diagrams.net")
    diagram = ET.SubElement(document, "diagram", id=path.stem, name=path.stem)
    model = ET.SubElement(diagram, "mxGraphModel", page="1", pageScale="1",
                          pageWidth=str(round(width + 50)), pageHeight=str(round(height + 50)))
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(identifier, label, style, x, y, w, h):
        cell = ET.SubElement(root, "mxCell", id=identifier, value=label, style=style, vertex="1", parent="1")
        ET.SubElement(cell, "mxGeometry", x=f"{x + 24:.2f}", y=f"{y + 24:.2f}",
                      width=f"{w:.2f}", height=f"{h:.2f}", attrib={"as": "geometry"})

    for obj in layout["objects"]:
        if obj["name"].startswith("cluster_"):
            group = obj["name"].removeprefix("cluster_")
            x, bottom, right, top = map(float, obj["bb"].split(","))
            left = width - right if mirror_x else x
            vertex("group-" + group, groups[group],
                   "rounded=1;arcSize=12;fillColor=#f8fafc;strokeColor=#94a3b8;fontColor=#0f172a;"
                   "fontSize=12;verticalAlign=top;spacingTop=4;connectable=0;",
                   left, height - top, right - x, top - bottom)

    for obj in layout["objects"]:
        name = obj["name"]
        if name not in nodes:
            continue
        node = nodes[name]
        cx, cy = map(float, obj["pos"].split(","))
        if mirror_x:
            cx = width - cx
        w, h = float(obj["width"]) * 72, float(obj["height"]) * 72
        fill, stroke, text = colors[name]
        shape = "rhombus;" if node.decision else "rounded=1;arcSize=12;"
        vertex("node-" + name, wrap(node.label),
               f"{shape}whiteSpace=wrap;fillColor={fill};strokeColor={stroke};fontColor={text};fontSize=12;",
               cx - w / 2, height - cy - h / 2, w, h)

    for index, (start, end, connector, label) in enumerate(edges):
        if connector == "~~~":
            continue
        style = "endArrow=block;endFill=1;strokeColor=#475569;fontColor=#334155;fontSize=10;"
        cell = ET.SubElement(root, "mxCell", id=f"edge-{index}", value=label,
                             style=style + ("dashed=1;" if connector == "-.->" else ""), edge="1", parent="1",
                             source="node-" + start, target="node-" + end)
        ET.SubElement(cell, "mxGeometry", relative="1", attrib={"as": "geometry"})
    ET.indent(document)
    ET.ElementTree(document).write(path, encoding="utf-8", xml_declaration=True)


def reflect_svg(svg: str, width: float) -> str:
    ET.register_namespace("", SVG_NAMESPACE)
    document = ET.fromstring(svg)
    group = document.find(f'{{{SVG_NAMESPACE}}}g[@class="graph"]')
    diagram = ET.Element(f"{{{SVG_NAMESPACE}}}g", transform=f"translate({width} 0) scale(-1 1)")
    for child in list(group):
        group.remove(child)
        diagram.append(child)
    group.append(diagram)
    for label in diagram.iter(f"{{{SVG_NAMESPACE}}}text"):
        # Reverse the reflection around each centered text anchor, preserving the reading order.
        x = float(label.get("x"))
        label.set("transform", f"translate({2 * x} 0) scale(-1 1)")
    return ET.tostring(document, encoding="unicode")


def export(source: Path) -> None:
    graph = parse(source)
    dot = dot_source(graph)
    layout = json.loads(subprocess.check_output(["dot", "-Tjson"], input=dot, text=True))
    mirror_x = any(line.strip() == "%% static-layout: mirror-x"
                   for line in source.read_text(encoding="utf-8").splitlines())
    svg = subprocess.check_output(["dot", "-Tsvg"], input=dot, text=True)
    svg = svg[svg.index("<svg"):]
    if mirror_x:
        svg = reflect_svg(svg, float(layout["bb"].split(",")[2]))
    svg_path = source.with_suffix(".svg")
    svg_path.write_text(svg, encoding="utf-8")
    subprocess.run(["inkscape", str(svg_path), "--export-dpi=144",
                    f"--export-filename={source.with_suffix('.png')}"], check=True)
    drawio_file(source.with_suffix(".drawio"), layout, graph, mirror_x)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", type=Path)
    for source in parser.parse_args().sources:
        export(source)
