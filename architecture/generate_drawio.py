from __future__ import annotations

import html
from datetime import datetime, timezone
from pathlib import Path


OUT_DIR = Path(__file__).resolve().parent


class Diagram:
    def __init__(self, diagram_id: str, name: str, width: int, height: int):
        self.diagram_id = diagram_id
        self.name = name
        self.width = width
        self.height = height
        self.cells: list[str] = [
            '<mxCell id="0"/>',
            '<mxCell id="1" parent="0"/>',
        ]
        self.next_id = 2

    def _id(self) -> str:
        value = str(self.next_id)
        self.next_id += 1
        return value

    @staticmethod
    def esc(value: str) -> str:
        return html.escape(value, quote=True)

    def shape(self, value: str, x: int, y: int, w: int, h: int, style: str, parent: str = "1") -> str:
        cell_id = self._id()
        self.cells.append(
            f'<mxCell id="{cell_id}" value="{self.esc(value)}" style="{style}" vertex="1" parent="{parent}">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
            f'</mxCell>'
        )
        return cell_id

    def text(self, value: str, x: int, y: int, w: int, h: int, size: int = 16, bold: bool = False) -> str:
        style = (
            "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;"
            f"fontSize={size};fontStyle={1 if bold else 0};fontColor=#111827;"
        )
        return self.shape(value, x, y, w, h, style)

    def edge(self, source: str, target: str, label: str = "", dashed: bool = False, color: str = "#2D7DBF") -> str:
        cell_id = self._id()
        dash = "dashed=1;dashPattern=6 4;" if dashed else ""
        style = (
            "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;"
            "endArrow=block;endFill=1;strokeWidth=2;"
            f"strokeColor={color};{dash}"
        )
        self.cells.append(
            f'<mxCell id="{cell_id}" value="{self.esc(label)}" style="{style}" edge="1" parent="1" source="{source}" target="{target}">'
            '<mxGeometry relative="1" as="geometry"/>'
            '</mxCell>'
        )
        return cell_id

    def xml(self) -> str:
        modified = datetime.now(timezone.utc).isoformat()
        body = "\n        ".join(self.cells)
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<mxfile host="app.diagrams.net" modified="{modified}" agent="Codex" version="24.7.17">
  <diagram id="{self.diagram_id}" name="{self.esc(self.name)}">
    <mxGraphModel dx="1500" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.width}" pageHeight="{self.height}" math="0" shadow="0">
      <root>
        {body}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
'''


S = {
    "title": "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontSize=40;fontStyle=1;fontColor=#111827;",
    "plus": "ellipse;whiteSpace=wrap;html=1;fillColor=#0B5C7A;strokeColor=#0B5C7A;fontColor=#ffffff;fontSize=22;fontStyle=1;",
    "left": "rounded=1;whiteSpace=wrap;html=1;fillColor=#0B4EA2;strokeColor=#0B4EA2;fontColor=#ffffff;fontStyle=1;fontSize=16;arcSize=8;",
    "band": "rounded=1;whiteSpace=wrap;html=1;fillColor=#F7FBFF;strokeColor=#8DBBFF;strokeWidth=1;arcSize=6;",
    "inner": "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#1E88E5;strokeWidth=2;",
    "tile": "rounded=1;whiteSpace=wrap;html=1;fillColor=#F8FBFF;strokeColor=#75B7E8;fontColor=#111827;fontSize=13;fontStyle=1;arcSize=16;",
    "agent": "rounded=1;whiteSpace=wrap;html=1;fillColor=#F7FBFF;strokeColor=#2E86C1;fontColor=#111827;fontSize=13;arcSize=5;",
    "cap": "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=none;fontColor=#111827;fontSize=14;",
    "dark": "rounded=1;whiteSpace=wrap;html=1;fillColor=#0E4A5A;strokeColor=#0E4A5A;fontColor=#ffffff;fontSize=14;arcSize=4;",
    "system": "rounded=0;whiteSpace=wrap;html=1;fillColor=#155E93;strokeColor=#155E93;fontColor=#ffffff;fontSize=14;",
    "module": "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#2E86C1;fontColor=#0F172A;fontSize=12;align=left;spacingLeft=8;verticalAlign=top;",
    "module_head": "rounded=0;whiteSpace=wrap;html=1;fillColor=#1769AA;strokeColor=#1769AA;fontColor=#ffffff;fontSize=13;fontStyle=1;",
    "tech_band": "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#3B82F6;strokeWidth=1;",
    "pale": "rounded=0;whiteSpace=wrap;html=1;fillColor=#EAF3FC;strokeColor=#A8C7E8;fontColor=#111827;fontSize=12;",
}


def add_section_label(d: Diagram, label: str, x: int, y: int, h: int, w: int = 132) -> str:
    return d.shape(label, x, y, w, h, S["left"])


def add_arrow_down(d: Diagram, x: int, y: int) -> None:
    d.shape("↕", x, y, 24, 24, "text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;fontSize=24;fontStyle=1;fontColor=#2E86C1;")


def application_architecture() -> Diagram:
    d = Diagram("ai-platform-application-architecture", "AI中台应用架构", 1500, 960)
    d.shape("+", 8, 18, 24, 24, S["plus"])
    d.shape("AI中台应用架构", 44, 8, 360, 58, S["title"])

    left_x = 14
    content_x = 156
    content_w = 1320

    add_section_label(d, "统一入口", left_x, 78, 64)
    d.shape("", content_x, 78, content_w, 64, S["band"])
    channels = ["Web 控制台", "API 调用", "业务系统嵌入", "企微/钉钉/飞书", "移动端", "运营后台"]
    for i, name in enumerate(channels):
        d.shape(name, 236 + i * 198, 88, 156, 44, S["tile"])
    add_arrow_down(d, 770, 142)

    add_section_label(d, "产品门户", left_x, 164, 96)
    d.shape("", content_x, 164, content_w, 96, S["inner"])
    menus = ["工作台", "智能体中心", "模型中心", "知识中心", "能力中心", "Prompt 中心", "评测中心", "发布中心", "观测中心", "系统管理"]
    for i, name in enumerate(menus):
        d.shape(name, 178 + i * 128, 184, 104, 54, S["tile"])
    add_arrow_down(d, 770, 260)

    add_section_label(d, "AI中台<br>核心能力", left_x, 284, 330)
    d.shape("", content_x, 284, content_w, 330, S["inner"])

    domains = [
        ("智能体生产域", ["低代码构建", "Workflow 编排", "模板市场", "版本管理", "调试运行"]),
        ("模型服务域", ["模型接入", "智能路由", "限流/降级", "成本控制", "模型评测"]),
        ("知识与记忆域", ["RAG 解析", "分片/嵌入", "索引/重排", "短期记忆", "长期记忆"]),
        ("能力治理域", ["Tool 注册", "Tool 调用", "MCP Server", "Tool 权限", "Schema 管理"]),
        ("Prompt/Skill 域", ["Prompt 模板", "Prompt 版本", "Prompt 评测", "Skill 模板", "Skill 复用"]),
        ("评测治理域", ["效果评测", "安全评测", "回归测试", "任务成功率", "知识库评测"]),
        ("发布运营域", ["API 发布", "Web 聊天页", "渠道发布", "密钥托管", "灰度发布"]),
        ("运行治理域", ["认证/权限", "租户隔离", "审计日志", "Token/延迟", "错误追踪"]),
    ]
    for row in range(2):
        for col in range(4):
            idx = row * 4 + col
            title, bullets = domains[idx]
            x = 178 + col * 316
            y = 304 + row * 142
            d.shape(title, x, y, 280, 30, "rounded=0;whiteSpace=wrap;html=1;fillColor=#1769AA;strokeColor=#1769AA;fontColor=#ffffff;fontSize=14;fontStyle=1;")
            d.shape("<br>".join(f"• {b}" for b in bullets), x, y + 30, 280, 92, "rounded=0;whiteSpace=wrap;html=1;fillColor=#F8FBFF;strokeColor=#75B7E8;fontColor=#111827;fontSize=13;align=left;spacingLeft=12;verticalAlign=top;")

    add_arrow_down(d, 770, 614)

    add_section_label(d, "编排运行", left_x, 636, 96)
    d.shape("", content_x, 636, content_w, 96, S["inner"])
    runtime = [
        ("自研 Agent Platform 适配层", "统一封装 Dify API / 模型 / 工具 / RAG / 记忆 / 审计"),
        ("Dify Web 编排器", "Workflow 画布 / 节点配置 / 调试运行"),
        ("Dify Runtime", "Workflow 执行 / Worker / Sandbox / 流式输出"),
        ("兼容适配器", "App / Workflow / Route / Credential / Knowledge Adapter"),
    ]
    for i, (title, sub) in enumerate(runtime):
        d.shape(f"<b>{title}</b><br>{sub}", 196 + i * 318, 654, 282, 54, S["cap"])
    add_arrow_down(d, 770, 732)

    add_section_label(d, "数据资产", left_x, 754, 74)
    d.shape("", content_x, 754, content_w, 74, S["band"])
    assets = ["Agent 定义", "Workflow DSL", "Prompt 版本", "Skill 版本", "Tool Schema", "MCP 连接", "知识库", "记忆库", "Trace/审计"]
    for i, name in enumerate(assets):
        d.shape(name, 178 + i * 142, 770, 118, 38, S["dark"])

    add_section_label(d, "外部适配", left_x, 848, 62)
    d.shape("", content_x, 848, content_w, 62, S["band"])
    integrations = ["模型厂商/私有模型", "向量库", "对象存储", "MCP Server", "企业系统 API", "统一身份源", "日志/监控平台"]
    for i, name in enumerate(integrations):
        d.shape(name, 178 + i * 184, 862, 150, 36, S["system"])

    d.shape(
        "边界原则：Dify 负责低代码编排与运行；AI 中台负责模型网关、工具治理、记忆、RAG、Prompt/Skill、评测、观测、发布、权限审计。",
        156,
        924,
        1320,
        28,
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#ECFDF5;strokeColor=#10B981;fontColor=#064E3B;fontSize=13;align=center;verticalAlign=middle;arcSize=6;",
    )
    return d


def module(d: Diagram, title: str, bullets: list[str], x: int, y: int, w: int, h: int) -> str:
    head = d.shape(title, x, y, w, 28, S["module_head"])
    value = "<br>".join(f"• {b}" for b in bullets)
    body = d.shape(value, x, y + 28, w, h - 28, S["module"])
    return body


def technical_architecture() -> Diagram:
    d = Diagram("agenthub-technical-architecture", "技术架构", 1600, 950)
    d.shape("+", 8, 18, 24, 24, S["plus"])
    d.shape("技术架构", 44, 8, 260, 58, S["title"])

    # Left governance rail.
    d.shape("可观测性", 10, 68, 210, 236, "rounded=0;whiteSpace=wrap;html=1;fillColor=#DCEEFF;strokeColor=#4D94D8;fontColor=#0B4EA2;fontSize=14;fontStyle=1;verticalAlign=top;")
    obs = ["日志中心 / ELK", "指标监控 / Prometheus", "链路追踪 / OpenTelemetry", "告警管理 / AlertManager"]
    for i, item in enumerate(obs):
        d.shape(item, 20, 104 + i * 48, 190, 34, S["pale"])

    d.shape("安全治理", 10, 318, 210, 188, "rounded=0;whiteSpace=wrap;html=1;fillColor=#DCEEFF;strokeColor=#4D94D8;fontColor=#0B4EA2;fontSize=14;fontStyle=1;verticalAlign=top;")
    sec = ["身份管理 / IAM", "API 安全 / 限流熔断", "RBAC / ABAC", "密钥管理 / Vault"]
    for i, item in enumerate(sec):
        d.shape(item, 20, 354 + i * 38, 190, 30, S["pale"])

    d.shape("DevOps", 10, 520, 210, 250, "rounded=0;whiteSpace=wrap;html=1;fillColor=#DCEEFF;strokeColor=#4D94D8;fontColor=#0B4EA2;fontSize=14;fontStyle=1;verticalAlign=top;")
    devops = ["代码管理 / GitLab", "镜像仓库 / Harbor", "依赖仓库 / Nexus", "CI/CD / Runner", "部署发布 / Rancher"]
    for i, item in enumerate(devops):
        d.shape(item, 20, 556 + i * 40, 190, 30, S["pale"])

    main_x, main_w = 250, 1160
    side_x = 1430

    # Presentation layer.
    d.shape("展现层", main_x, 68, main_w, 96, S["tech_band"])
    d.shape("PC 端", main_x + 20, 102, 74, 34, "text;html=1;strokeColor=none;fillColor=none;fontSize=14;fontStyle=1;fontColor=#0B4EA2;")
    pc_items = ["自研控制台", "Dify Web 编排器", "管理后台", "评测看板", "观测看板"]
    for i, item in enumerate(pc_items):
        d.shape(item, main_x + 120 + i * 154, 84, 136, 58, S["pale"])
    d.shape("移动端", main_x + 900, 102, 74, 34, "text;html=1;strokeColor=none;fillColor=none;fontSize=14;fontStyle=1;fontColor=#0B4EA2;")
    d.shape("H5 / Mobile", main_x + 980, 84, 150, 58, S["pale"])
    d.shape("HTTPS / REST / JSON / SSE", main_x + 310, 166, 220, 24, "text;html=1;strokeColor=none;fillColor=none;fontSize=12;fontColor=#0B4EA2;align=center;")
    d.shape("JWT / OAuth2 / OIDC", main_x + 650, 166, 200, 24, "text;html=1;strokeColor=none;fillColor=none;fontSize=12;fontColor=#0B4EA2;align=center;")

    # Access layer.
    d.shape("接入层", main_x, 194, main_w, 48, S["tech_band"])
    access = ["Nginx / Ingress", "API Gateway", "SSO 认证", "权限校验", "路由适配", "限流熔断", "WAF"]
    for i, item in enumerate(access):
        d.shape(item, main_x + 18 + i * 160, 202, 140, 30, S["pale"])

    # Governance layer.
    d.shape("服务治理层", main_x, 260, main_w, 48, S["tech_band"])
    gov = ["服务发现", "配置中心", "负载均衡", "重试/降级", "策略控制", "Trace 注入", "审计采集"]
    for i, item in enumerate(gov):
        d.shape(item, main_x + 18 + i * 160, 268, 140, 30, S["pale"])

    # Business service layer.
    d.shape("业务服务层", main_x, 326, main_w, 248, S["tech_band"])
    d.shape("Agent Platform 适配层 / 核心业务", main_x + 350, 334, 330, 24, "text;html=1;strokeColor=none;fillColor=none;fontSize=13;fontStyle=1;fontColor=#0B4EA2;align=center;")
    bodies = []
    bodies.append(module(d, "生成中心", ["Agent 管理", "模板市场", "Prompt 管理", "Skill 管理", "发布中心"], main_x + 14, 362, 156, 162))
    bodies.append(module(d, "模型中心", ["模型接入", "路由策略", "限流降级", "成本控制", "模型评测"], main_x + 178, 362, 156, 162))
    bodies.append(module(d, "记忆中心", ["短期记忆", "长期记忆", "提取压缩", "召回增强", "用户画像"], main_x + 342, 362, 156, 162))
    bodies.append(module(d, "能力中心", ["Tool 注册", "Schema 校验", "MCP Server", "Tool 权限", "连接管理"], main_x + 506, 362, 156, 162))
    bodies.append(module(d, "知识中心", ["文档解析", "分片嵌入", "索引重排", "向量召回", "知识库评测"], main_x + 670, 362, 156, 162))
    bodies.append(module(d, "治理中心", ["RBAC/租户", "审计日志", "效果评测", "安全评测", "回归测试"], main_x + 834, 362, 156, 162))
    bodies.append(module(d, "发布观测", ["API 发布", "SSE 代理", "Token/延迟", "首 Token", "错误追踪"], main_x + 998, 362, 148, 162))

    # Dify core and AI service.
    d.shape("Dify 编排内核", main_x, 590, 620, 114, S["tech_band"])
    dify_items = ["Dify Web<br>Workflow 画布", "Dify API", "Workflow Runtime", "Worker", "Sandbox", "Dify KB<br>可选复用"]
    dify_ids = []
    for i, item in enumerate(dify_items):
        dify_ids.append(d.shape(item, main_x + 16 + i * 98, 622, 88, 52, S["pale"]))

    d.shape("AI 服务层", main_x + 640, 590, 520, 114, S["tech_band"])
    ai_items = ["模型网关<br>OpenAI Compatible", "RAG 服务", "Tool/MCP<br>调用服务", "Memory 服务", "Eval/Judge"]
    ai_ids = []
    for i, item in enumerate(ai_items):
        ai_ids.append(d.shape(item, main_x + 656 + i * 98, 622, 88, 52, S["pale"]))

    # Event layer.
    d.shape("事件驱动层", main_x, 722, main_w, 46, S["tech_band"])
    events = ["Kafka / Redis Stream", "运行日志", "异步评测", "文档解析任务", "消息监控"]
    for i, item in enumerate(events):
        d.shape(item, main_x + 150 + i * 180, 730, 150, 28, S["pale"])

    # Data layer.
    d.shape("数据层", main_x, 786, main_w, 72, S["tech_band"])
    data = ["Platform DB<br>PostgreSQL", "Dify DB<br>PostgreSQL", "Redis Cluster", "对象存储<br>MinIO/S3", "向量库<br>pgvector/Milvus", "日志检索<br>ES/ClickHouse", "密钥库<br>Vault"]
    for i, item in enumerate(data):
        d.shape(item, main_x + 18 + i * 160, 802, 140, 38, S["pale"])

    # Infra layer.
    d.shape("容器与基础设施层", main_x, 874, main_w, 54, S["tech_band"])
    infra = ["Linux", "Kubernetes", "Docker", "私有云/公有云", "服务网格", "NFS/ISCSI", "网络 Calico/Cilium"]
    for i, item in enumerate(infra):
        d.shape(item, main_x + 80 + i * 145, 888, 120, 28, S["pale"])

    # Right ecosystem.
    d.shape("集成生态", side_x, 68, 150, 704, "rounded=0;whiteSpace=wrap;html=1;fillColor=#DCEEFF;strokeColor=#4D94D8;fontColor=#0B4EA2;fontSize=16;fontStyle=1;verticalAlign=top;")
    ecosystems = [
        "Dify 官方升级",
        "OpenAI / DeepSeek",
        "通义 / 私有模型",
        "MCP Server",
        "企业系统<br>PLM/ERP/MES/OA",
        "中台<br>数据/知识/技术",
        "B2B/G<br>Microsoft Graph",
    ]
    for i, item in enumerate(ecosystems):
        d.shape(item, side_x + 18, 112 + i * 84, 114, 42, S["pale"])

    # Key interaction arrows.
    d.edge(dify_ids[2], ai_ids[0], "模型调用", False, "#0EA5E9")
    d.edge(dify_ids[2], ai_ids[1], "RAG 召回", False, "#0EA5E9")
    d.edge(dify_ids[2], ai_ids[2], "工具/MCP", False, "#0EA5E9")
    d.edge(dify_ids[2], ai_ids[3], "记忆注入", False, "#0EA5E9")
    d.edge(bodies[6], dify_ids[1], "发布/运行 API", False, "#16A34A")
    d.edge(bodies[0], dify_ids[0], "编辑入口", True, "#64748B")

    # Draw ecosystem connectors manually as label-only arrows to right rail.
    # Use invisible anchor shapes to keep arrows valid.
    anchor_model = d.shape("", side_x + 10, 196, 1, 1, "rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=none;")
    anchor_mcp = d.shape("", side_x + 10, 364, 1, 1, "rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=none;")
    anchor_biz = d.shape("", side_x + 10, 448, 1, 1, "rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=none;")
    d.edge(ai_ids[0], anchor_model, "Provider API", True, "#64748B")
    d.edge(ai_ids[2], anchor_mcp, "MCP 协议", True, "#64748B")
    d.edge(ai_ids[2], anchor_biz, "业务 API", True, "#64748B")

    # Legend.
    d.shape("图例", 1430, 794, 150, 128, "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#111827;fontStyle=1;verticalAlign=top;")
    d.shape("实线：同步调用", 1450, 826, 110, 20, "text;html=1;strokeColor=none;fillColor=none;fontSize=12;align=left;")
    d.shape("虚线：异步/适配", 1450, 854, 110, 20, "text;html=1;strokeColor=none;fillColor=none;fontSize=12;align=left;")
    d.shape("蓝色：运行链路", 1450, 882, 110, 20, "text;html=1;strokeColor=none;fillColor=none;fontSize=12;align=left;")

    return d


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "应用架构.drawio": application_architecture().xml(),
        "技术架构.drawio": technical_architecture().xml(),
    }
    for name, content in files.items():
        (OUT_DIR / name).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
