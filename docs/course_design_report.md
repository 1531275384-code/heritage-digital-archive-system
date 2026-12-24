# 面向非遗数字资源的智能档案检索、数据治理与授权溯源系统设计与实现

本科课程设计报告

| 封面信息 | 内容 |
| --- | --- |
| 课程名称 | 关系数据库 |
| 学生姓名 | __________________ |
| 学号 | __________________ |
| 指导教师 | __________________ |
| 报告日期 | 2026 年 12 月 |

<a id="heading-1"></a>

## 中文摘要

非遗数字档案需要将项目、传承人、技艺、作品与授权记录关联起来。面向目录资料格式不一、主题发现困难、实体关系分散和许可难追查等问题，本设计在 Python、Flask 与 SQLite 上实现了统一的课程实验系统。关系数据库以业务编号、复合外键和事务保存核心事实，配合 CSV、嵌套 JSON 和媒体版本台账完成数据交换、批次治理及文件登记。检索采用字符级一元、二元特征和按字段构建的稀疏 TF-IDF，以加权余弦返回相关作品和字段贡献。带类型邻接表及广度优先搜索用于生成可追查的关联路径。授权服务按申请、审核、许可与操作记录构建证据链，以流式 SHA-256 核对登记文件的字节完整性。

基于预设目录事实规则构建的检索评价实验包含 48 条模拟查询，其中 12 条用于权重校准，36 条用于测试。多字段方法的 NDCG@10 和 Recall@10 分别为 0.861 和 0.924，单字段方法分别为 0.598 和 0.619。多字段方法的热请求 P95 为 12.167 ms。三档容量实验最大为 99,327 条核心业务记录。85 项自动化测试及三个浏览器业务场景均通过。实验反映本机单进程、课程模拟档案及已声明查询条件下的效果。

关键词：非物质文化遗产，关系数据库，多字段检索，广度优先搜索，数据治理，授权溯源

<a id="heading-2"></a>

## Abstract

Intangible cultural heritage archives need stable links among catalog projects, practitioners, techniques, digital works, and authorization records. This course project addresses inconsistent data formats, limited topical discovery, scattered entity relations, and fragmented licensing evidence. The system uses Python, Flask, and SQLite. Business identifiers, composite foreign keys, and transactions preserve catalog and authorization facts. CSV, nested JSON, and a media version register support exchange, batch validation, and file registration. Retrieval uses character unigrams and bigrams, sparse field-specific TF-IDF, and weighted cosine scores that expose field contributions. Breadth-first search on typed adjacency lists returns traceable relation paths. The provenance service assembles applications, reviews, licenses, and audit entries, and verifies registered file bytes using streaming SHA-256.

The retrieval evaluation uses 48 synthetic queries with relevance grades derived from predefined catalog facts. Of these, 12 queries were used for weight calibration and 36 for testing. Weighted retrieval achieved an NDCG@10 of 0.861 and a Recall@10 of 0.924, compared with 0.598 and 0.619 for title-only retrieval. Its warm-request P95 was 12.167 ms. The largest capacity fixture contained 99,327 core records. All 85 automated tests and three live-browser workflows passed. The results describe the simulated collection and the documented single-machine test conditions.

Keywords: intangible cultural heritage, relational database, multi-field retrieval, breadth-first search, data governance, authorization provenance

## 目录

<!-- toc:start -->
- [第一章　绪论](#heading-3)
  - [1.1　项目背景](#heading-4)
  - [1.2　实际应用问题](#heading-5)
  - [1.3　项目建设目标](#heading-6)
  - [1.4　项目主要工作](#heading-7)
  - [1.5　报告组织结构](#heading-8)
- [第二章　应用场景与需求分析](#heading-9)
  - [2.1　应用对象](#heading-10)
  - [2.2　业务需求](#heading-11)
  - [2.3　用户角色及权限](#heading-12)
  - [2.4　功能需求](#heading-13)
  - [2.5　非功能需求](#heading-14)
  - [2.6　主要业务流程](#heading-15)
  - [2.7　应用案例](#heading-16)
- [第三章　系统总体设计](#heading-17)
  - [3.1　问题、算法、数据、算力四维总体框架](#heading-18)
  - [3.2　系统技术架构](#heading-19)
  - [3.3　系统功能模块](#heading-20)
  - [3.4　数据流与模块调用关系](#heading-21)
  - [3.5　技术选型及依据](#heading-22)
- [第四章　数据体系与数据库设计](#heading-23)
  - [4.1　数据需求与数据来源](#heading-24)
  - [4.2　结构化、半结构化及非结构化数据](#heading-25)
  - [4.3　数据库概念结构设计](#heading-26)
  - [4.4　E-R 图与实体关系分析](#heading-27)
  - [4.5　关系模式与数据字典](#heading-28)
  - [4.6　主键、外键、函数依赖及范式分析](#heading-29)
  - [4.7　数据库物理设计](#heading-30)
  - [4.8　约束、视图、索引与触发器](#heading-31)
  - [4.9　事务与数据一致性](#heading-32)
  - [4.10　CSV 及 JSON 数据组织](#heading-33)
  - [4.11　数据转换与 ETL 流程](#heading-34)
  - [4.12　数据质量控制](#heading-35)
  - [4.13　模拟数据生成及统计](#heading-36)
- [第五章　核心算法设计与实现](#heading-37)
  - [5.1　算法总体设计](#heading-38)
  - [5.2　文本预处理与特征提取](#heading-39)
  - [5.3　TF-IDF 算法原理](#heading-40)
  - [5.4　余弦相似度及多字段加权检索](#heading-41)
  - [5.5　检索算法实现及复杂度分析](#heading-42)
  - [5.6　非遗多实体图结构构建](#heading-43)
  - [5.7　BFS 关联分析与路径生成](#heading-44)
  - [5.8　授权证据链构建与核验](#heading-45)
  - [5.9　数字文件完整性核验](#heading-46)
  - [5.10　核心算法模块的协同机制](#heading-47)
- [第六章　技术架构与算力设计](#heading-48)
  - [6.1　软件运行环境](#heading-49)
  - [6.2　系统分层架构](#heading-50)
  - [6.3　算法计算资源需求](#heading-51)
  - [6.4　数据库查询处理机制](#heading-52)
  - [6.5　CPU 及内存使用](#heading-53)
  - [6.6　检索索引与计算效率优化](#heading-54)
  - [6.7　系统部署与运行方式](#heading-55)
- [第七章　系统功能实现](#heading-56)
  - [7.1　非遗数字档案管理](#heading-57)
  - [7.2　传承人与技艺管理](#heading-58)
  - [7.3　智能资源检索](#heading-59)
  - [7.4　多实体关联可视化](#heading-60)
  - [7.5　多格式数据管理](#heading-61)
  - [7.6　授权申请与审核](#heading-62)
  - [7.7　授权证据链追溯](#heading-63)
  - [7.8　数据统计与综合应用案例](#heading-64)
- [第八章　实验设计与结果分析](#heading-65)
  - [8.1　实验环境与数据集](#heading-66)
  - [8.2　评价指标](#heading-67)
  - [8.3　智能检索算法对照实验](#heading-68)
  - [8.4　关联分析实验](#heading-69)
  - [8.5　授权证据链核验实验](#heading-70)
  - [8.6　数据质量及数据转换实验](#heading-71)
  - [8.7　数据库查询性能实验](#heading-72)
  - [8.8　计算资源消耗与并发实验](#heading-73)
  - [8.9　综合实验结果分析](#heading-74)
- [第九章　系统测试](#heading-75)
  - [9.1　测试环境及方案](#heading-76)
  - [9.2　数据库及完整性测试](#heading-77)
  - [9.3　算法功能测试](#heading-78)
  - [9.4　系统接口及权限测试](#heading-79)
  - [9.5　事务、并发及备份恢复测试](#heading-80)
  - [9.6　系统端到端测试](#heading-81)
  - [9.7　测试结果汇总](#heading-82)
- [第十章　总结](#heading-83)
  - [10.1　项目建设成果](#heading-84)
  - [10.2　项目技术特色](#heading-85)
  - [10.3　项目应用价值](#heading-86)
- [参考文献](#heading-87)
- [附录 A　核心关系模式及数据库字段](#heading-88)
  - [A.1　业务关系字段及主码](#heading-89)
  - [A.2　核心关系参照](#heading-90)
  - [A.3　视图与复合索引查阅](#heading-91)
- [附录 B　核心算法伪代码及关键代码](#heading-92)
  - [B.1　检索过程](#heading-93)
  - [B.2　多实体广度优先遍历](#heading-94)
  - [B.3　证据读取与文件核验](#heading-95)
- [附录 C　系统运行及复现实验说明](#heading-96)
  - [C.1　初始化、索引与启动](#heading-97)
  - [C.2　复现实验及全量测试](#heading-98)
  - [C.3　浏览器与图表](#heading-99)
- [附录 D　课程知识点对应关系](#heading-100)
<!-- toc:end -->

<a id="heading-3"></a>

## 第一章　绪论

<a id="heading-4"></a>

### 1.1　项目背景

《保护非物质文化遗产公约》提出识别、记录、保护与传承，并要求建立和更新相关清单［1］。在数字化管理中，清单、策展图片、活动材料和使用许可通常具有不同记录粒度。一个项目可以有多名传承人及多项技艺，一件作品也可以产生多个登记版本及多个用途不同的申请。项目编号、作品编号和申请编号构成串联这些材料的基础。

本课题以非遗档案及其授权办理为应用环境，以可复现的课程模拟数据开展设计与实验。模拟项目、人物与媒体样本的用途和来源均在仓库中说明。对真实业务的适用性需要结合机构的编目规则、档案授权制度及现场测量。

<a id="heading-5"></a>

### 1.2　实际应用问题

目录归集需要消除相同实体在不同文件中的标识差异，并给出整批接受或拒收的依据。资源发现需要处理只知道材料、工序或传承人而不知道作品标题的查询。关联浏览需要说明每一步经过哪个实体和哪条关系。授权复核则必须区分申请事实、最终审核、许可期限、审计事件与当前文件版本，每类事实的缺项应可被识别。

<a id="heading-6"></a>

### 1.3　项目建设目标

表 1-1　实际问题、方案与应用价值

| 问题 | 技术方案 | 功能与价值 |
| --- | --- | --- |
| 档案分散、格式不一 | 业务编号、外键、批次事务 | 目录可交换，异常可定位，作品与来源可复查 |
| 主题搜索依赖题名 | 字符特征、按字段稀疏排序 | 从技艺、摘要及作者等入口发现资源，查看排序依据 |
| 实体关系复杂 | 类型图与有限深度 BFS | 在详情中查看可核对的最短关联路径 |
| 授权事实散落 | 关系核验、审计匹配及指纹比较 | 按申请追查办理过程，区分许可范围和文件字节一致性 |

<a id="heading-7"></a>

### 1.4　项目主要工作

在现有关系数据库项目上增量建设，保留核心档案、统计与授权事务。数据层形成可迁移的扩展表和公开样例。算法层实现检索、关联和证据核验，以现有 Flask 业务服务组织网页及 API。运行层选择 CPU 优先的单体部署，通过索引、查询重写和可失效缓存减少重复计算。实验层分别验证可用性、检索质量、容量及端到端办理。

<a id="heading-8"></a>

### 1.5　报告组织结构

第二章把应用案例转为角色和验收要求。第三至第六章依次说明总体结构、数据模型、算法和运行资源。第七章以实际页面串联功能。第八、九章给出对照实验和回归证据，第十章归纳成果与适用范围。附录汇集字段、源码、运行命令及课程知识点。

<a id="heading-9"></a>

## 第二章　应用场景与需求分析

<a id="heading-10"></a>

### 2.1　应用对象

保护机构及档案管理人员维护项目、活动、媒体及来源台账。传承人可核对所参与项目和本人作品。专家需要清晰掌握申请条款、档案与办理状态，并形成唯一最终决定。研究者、设计师和其他使用者需要按主题查找已公开的数字资源，浏览关联路径并提交使用申请。

<a id="heading-11"></a>

### 2.2　业务需求

归档以项目为基础，同时记录地区、参与人、技艺和活动。作品必须由项目参与人创作，发布后才进入公开检索。授权申请保留所选作品、用途、使用范围和有效期窗口。审核决定和发证由同一事务执行，后续复核沿申请定位许可证及对应的办理记录。

<a id="heading-12"></a>

### 2.3　用户角色及权限

表 2-1　用户角色及权限范围

| 账号角色 | 档案与数据 | 授权与证据 |
| --- | --- | --- |
| 管理员 admin | 维护档案和用户，发布、归档，目录导入及媒体登记 | 查阅全局申请、审核结果和审计 |
| 传承人 inheritor | 按参与关系访问项目，维护本人草稿 | 查阅本人作品相关申请及许可 |
| 专家 expert | 读取审核所需档案与公开资源 | 办理待审申请，查看本人经办及符合权限的证据 |
| 普通用户 user | 浏览、检索公开档案与作品 | 提交申请，撤回本人待审申请，查询本人结果 |

匿名调用可读取公开检索范围，授权证据接口要求登录。页面入口只提供角色对应的操作，服务端仍用当前账号及资源归属复查。停用账号通过请求时重读状态生效。

![图 2-1　角色与核心业务用例](report_assets/application/use_cases.png)

<a id="heading-13"></a>

### 2.4　功能需求

核心功能包括目录及作品全生命周期管理、带字段贡献的排序与分页、最多四跳关联查询、角色受限的授权办理及证据展示、目录包治理和按地区或状态统计。业务编号精确查询与自然语言短语搜索共用访问控制，筛选参数由后端解析并绑定。

<a id="heading-14"></a>

### 2.5　非功能需求

完整性通过主外键、检查约束与写事务验收。可解释性以字段贡献、关系路径和分项核验为交付依据。可复现性通过固定种子、独立 SQLite 文件及原始结果留档验证。桌面部署应能依 README 在 Python 环境启动，在同一局域运行条件下对性能和资源使用进行测量。

<a id="heading-15"></a>

### 2.6　主要业务流程

归集流程为接收目录、字段校验、按业务编号解析父项、写入草稿和归档发布。使用流程为浏览检索、读取详情、提出申请、专家处理及查询许可。证据流程由记录归属校验开始，随后对目录、审核、有效期、操作记录及媒体分别核验。

![图 2-2　资源发现与申请流程](report_assets/application/discovery.png)

![图 2-3　作品来源及授权证据复核流程](report_assets/application/trace.png)

<a id="heading-16"></a>

### 2.7　应用案例

表 2-2　主要应用案例

| 案例 | 主要角色与输入 | 输出与验收依据 |
| --- | --- | --- |
| 主题检索到申请 | 普通用户，关键词、筛选、作品编号及请求条款 | 相关作品、关系路径、已提交申请编号。原始申请可回查 |
| 档案到证据复核 | 申请人或具有归属权限的角色，申请及可选文件版本 | 证据节点、许可状态、日志和文件核验。缺项保持独立状态 |
| 目录到公开检索 | 管理员，嵌套目录和已存在的参与者 | 合格行数或拒收原因，发布后新索引可查。草稿保持受限 |

<a id="heading-17"></a>

## 第三章　系统总体设计

<a id="heading-18"></a>

### 3.1　问题、算法、数据、算力四维总体框架

以“作品可发现、关系可解释、许可可复核”为业务目标，稳定编号先将分散记录连接成关系事实。向量与图由同一可见目录派生，用于排序和浏览。证据链回到授权事务和日志读取事实。CPU 执行规范化、SQL、稀疏累加与文件分块校验，SQLite 及磁盘文件持久化原始业务记录，当目录变化时可重建派生结果。

![图 3-1　四维总体框架](report_assets/application/framework.png)

<a id="heading-19"></a>

### 3.2　系统技术架构

系统按展示、接口、业务、算法、持久化和运行环境组织。应用工厂注册 Blueprint 并配置请求连接。Web 层处理参数、认证和响应，业务服务统一计算可见性、编排数据库操作，算法模块处理值对象、稀疏字段、邻接项及核验结果。

![图 3-2　六层系统技术架构](report_assets/stage5/architecture.png)

<a id="heading-20"></a>

### 3.3　系统功能模块

表 3-1　功能模块与数据边界

| 模块 | 主要组成 | 数据边界 |
| --- | --- | --- |
| 目录管理 | 项目、人物、技艺、活动、作品及统计 | 关系表、访问规则、发布状态 |
| 发现与浏览 | 搜索索引、相关资源、类型图及详情 | 有权限的语料、节点与边 |
| 授权与追溯 | 申请、撤回、终审、发证、证据 JSON | 同一申请链、审计、可选文件 |
| 治理与部署 | 目录交换、质量批次、根目录、WSGI | SQLite、CSV/JSON、媒体和本地索引 |

<a id="heading-21"></a>

### 3.4　数据流与模块调用关系

在线请求由路由调用服务，服务通过 db.py 取得当前请求连接。跨表读取使用一个读快照，事务内写业务记录和版本标记。公开导入经过校验与暂存，作品发布后进入可见集合。用户搜索读取当前版本键，缓存缺失时构建或装载派生结构。保留普通用户发现入口和管理员数据治理入口之间的发布边界。

![图 3-3　模块调用与 SQL 访问边界](report_assets/stage5/modules.png)

![图 3-4　数据更新、派生索引和查询输出](report_assets/stage5/dataflow.png)

<a id="heading-22"></a>

### 3.5　技术选型及依据

SQLite 无需独立数据库服务，易于重复建库及直接复核查询计划，支持本设计所需的事务、复合外键、视图与触发器。Flask、Jinja2 和原生 JavaScript 使 API 与展示可独立验证。稀疏字典、计数器、堆和队列直接由 Python 标准库提供。Waitress 的单进程、多线程模型支持 Windows，便于控制 SQLite 写入边界和权限缓存生命周期［9］。

<a id="heading-23"></a>

## 第四章　数据体系与数据库设计

<a id="heading-24"></a>

### 4.1　数据需求与数据来源

业务数据涵盖项目清单、参与关系、技艺与活动、作品元数据、办理和审计，以及来源、文件版本与批次诊断。公开目录使用自行编写的“双色纸带编排”等课程样本，公开媒体为自行生成的几何图案、波形、灰阶视频与文本。项目来源按提供方和外部标识登记，作为归集线索。[样本与组织说明](../data/README.md)

<a id="heading-25"></a>

### 4.2　结构化、半结构化及非结构化数据

表 4-1　数据形式与作用

| 数据形态 | 组织单元 | 实际用途 |
| --- | --- | --- |
| SQLite | 稳定业务编号、内部主码及外码 | 事务提交、唯一性检查、授权状态推导和历史查询 |
| CSV | 固定表头，一行一条关系记录 | 分表交换、13 表白名单统计快照，以及分规模行数统计 |
| JSON | 项目对象、技艺数组、来源数组 | 保留目录嵌套关系，承载 Flask 接口的分页数据及状态 |
| 媒体 | 受控根目录内的文件和相对路径 | 图片、音频、视频和文档保留原始字节，库内登记版本、大小、类别和 SHA-256 |
| 稀疏矩阵 | 项目行、属性列、二值非零项 | 使用行键、列词表及矩阵形状复核离线项目特征 |

离线标签特征样本为项目级二值 CSR。在线检索按作品构建字段级 TF-IDF 倒排表，两者的行语义和权重不同。媒体保留原始字节，目录只索引文本元数据。

<a id="heading-26"></a>

### 4.3　数据库概念结构设计

地区、项目、传承人、技艺、作品与活动属于档案域。两张桥表表达项目—传承人和活动—项目联系。申请、审核、许可与操作日志构成办理域。批次、来源和文件台账属于治理域。账号通过可空唯一外键在传承人角色与档案之间建立关联。

<a id="heading-27"></a>

### 4.4　E-R 图与实体关系分析

![图 4-1　核心及治理实体的外键关系](report_assets/erd_v6.png)

图 4-1 覆盖 16 张业务表及 21 组外键。最终 v7 的 archive_revision 为不参与业务外键的单行运行元数据。项目与技艺、作品为一对多，申请与最终审核、申请与许可可选一对一。许可的唯一申请外键对应申请的制度性唯一，审核共享申请主码。作品与项目、创作者除独立引用外，还以联合外键引用实际参与关系［2，6］。完整可编辑关系见[E-R 源文件](erd.mmd)。

<a id="heading-28"></a>

### 4.5　关系模式与数据字典

13 张原有核心表和 3 张扩展业务表的字段见附录 A。公共名录使用稳定编号作交换键，数据库内部以整数主码连接。数据库版本 7 另外保留一个派生缓存版本表。三个扩展关系的候选键和状态职责如下。

表 4-2　三张扩展关系的字段、键及约束

| 关系与候选码 | 由键确定的记录内容 | 引用与检查 |
| --- | --- | --- |
| import_batch，batch_id | source_file、format、imported_at、status、inserted_rows、quality_result | 一次尝试一行，重复文件可产生多个批次，拒收时写入数必须为零 |
| project_source，source_id 或 (provider, external_id) | project_id、batch_id、source_type、provider、external_id、collected_on | 项目与批次外键，来源类型受枚举约束，采集日规范化 |
| work_asset，asset_id 或 (work_id, version) | relative_path、media_type、byte_size、sha256、registered_at | (work_id, media_type) 复合外键，版本正整数，大小上限 16 MiB，摘要为 64 个小写十六进制字符 |

<a id="heading-29"></a>

### 4.6　主键、外键、函数依赖及范式分析

第一范式要求一列只保存一个原子值。例如，多名传承人以独立的关联行表示。第二范式要求非主属性完全依赖每个候选码。project_inheritor 中有 (project_id, inheritor_id) → participation_role，单一分量无法决定参与角色。第三范式要求每个非平凡依赖的决定项为超码，或被决定属性属于某个候选码。以 ich_project 为例，project_id 与 project_code 都能决定其他列。地区名称留在 region，避免在项目关系内部形成 project_id → region_id → region_name。来源表的候选码为 source_id 或 (provider, external_id)，external_id 单列允许在不同提供方重复。

按本项目列出的业务依赖，上述目录和关联模式满足第三范式。work_asset 保留 media_type，有 work_id → media_type，构成对组合候选码 (work_id, version) 的部分依赖。父表唯一键与子表的 (work_id, media_type) 复合外键约束这一冗余值，逻辑查询也能通过连接获得类别字段。审核的条件生成列负责参照完整性，范式分析针对基本业务属性。SQLite 可空列上的 UNIQUE 允许多个 NULL，因而 system_user.inheritor_id 的唯一外键仅限定已关联账号［2，6］。

<a id="heading-30"></a>

### 4.7　数据库物理设计

SQLite 连接启用外键及递归触发器，初始化配置 WAL。字段采用 STRICT 表及约束检查，并以稳定业务编号和主码服务不同查询。数据库从较旧版本执行增量 DDL，将结构核查与 PRAGMA user_version 写入同一事务。v6 新增三张治理表，v7 添加 archive_revision、两个复合索引和一个公开作品部分索引，原项目授权业务可继续访问历史记录。

项目参与关系采用组合主码表达多对多联系。主码禁止同一配对重复，两个外码保证引用的父实体存在。非空检查约束限定角色属性的取值，引用动作定义父记录更新或删除时的约束行为。以下为[建表源码](../sql/01_schema.sql)。

```sql
CREATE TABLE project_inheritor (
    project_id INTEGER NOT NULL,
    inheritor_id INTEGER NOT NULL,
    participation_role TEXT NOT NULL CHECK (length(trim(participation_role)) > 0),
    PRIMARY KEY (project_id, inheritor_id),
    FOREIGN KEY (project_id) REFERENCES ich_project (project_id)
        ON UPDATE RESTRICT ON DELETE CASCADE,
    FOREIGN KEY (inheritor_id) REFERENCES inheritor (inheritor_id)
        ON UPDATE RESTRICT ON DELETE CASCADE
) STRICT, WITHOUT ROWID;
```

<a id="heading-31"></a>

### 4.8　约束、视图、索引与触发器

最终结构包含 6 个视图、23 个显式索引和 53 个触发器［2，6］。v_project_overview 汇总项目统计，v_project_inheritors 展开参与关系，v_application_status 以审核和撤回事实推导状态，v_work_authorization 关联作品与许可，v_pending_reviews 服务待审队列，v_region_statistics 递归汇总地区。两个复合索引分别服务地区类别筛选和授权历史查询。公开分页使用仅覆盖已发布作品的部分索引。写入触发器约束地区层级、归档及授权状态转换，同时生成审计事件并更新缓存版本。

参与人视图将参与关系与项目、传承人目录做等值连接，再投影为业务字段，用于从项目查看参与人清单。它对应关系代数的连接与投影，并保留基础关系中的键和属性分工。以下为[视图源码](../sql/03_views.sql)。

```sql
CREATE VIEW v_project_inheritors AS
SELECT p.project_id, p.project_code, p.project_name,
       i.inheritor_id, i.inheritor_code, i.full_name, pi.participation_role
FROM project_inheritor pi
JOIN ich_project p ON p.project_id = pi.project_id
JOIN inheritor i ON i.inheritor_id = pi.inheritor_id;
```

统计服务取活动开始时间的 UTC 年份，按年分组计数，再由 HAVING 在聚合后筛除低于阈值的分组。阈值通过参数绑定传入。以下为[统计查询源码](../services/report_service.py)。

```sql
SELECT cast(substr(starts_at, 1, 4) AS INTEGER) AS year, count(*) AS event_count
FROM event GROUP BY year HAVING count(*) >= ? ORDER BY year
```

发证前触发器检查对应申请是否已有通过审核的记录。条件不满足时，SQLite 中止当前 INSERT，外层写事务负责回滚。该约束把跨表业务规则落实到数据库写入路径。以下为[触发器源码](../sql/05_triggers.sql)。

```sql
CREATE TRIGGER trg_license_approved_only
BEFORE INSERT ON license_record
WHEN NOT EXISTS (
    SELECT 1 FROM review_record
    WHERE application_id = NEW.application_id AND decision = 'approved'
)
BEGIN
    SELECT RAISE(ABORT, 'license requires an approved review');
END;
```

类别索引可支持按类别定位名录。复现实验把 EXPLAIN QUERY PLAN 前缀加到实际使用的参数化查询，并对照查询计划与结果集。该例对应物理访问路径的选择。以下摘自[索引定义](../sql/04_indexes.sql)和[查询计划脚本](../scripts/analyze_query_plans.py)，SQL 已按版面换行。

```sql
CREATE INDEX idx_project_category ON ich_project(category);
EXPLAIN QUERY PLAN SELECT project_id, project_name
FROM ich_project WHERE category=? ORDER BY project_id;
```

<a id="heading-32"></a>

### 4.9　事务与数据一致性

审核服务以 BEGIN IMMEDIATE 取得写事务，在事务内复查待审状态并插入终审结论。当审核结论为 approved 时，生成列给出应有关联许可的申请编号，延迟外键在提交时核验相应许可是否存在。许可写入失败或审核状态已改变时，事务撤销审核与相关审计。并行审核只能由一个成功改变待审状态。WAL 允许读取者维持已经建立的快照，同时允许另一连接写入，SQLite 的写路径仍是单写者［6，7］。

写事务上下文确保审核、许可及日志作为一个原子操作完成。提交时也可能触发完整性检查，因此 COMMIT 和业务写入均由同一异常分支保护。这是事务原子性与一致性在项目中的直接实现。代码摘自 [db.py](../db.py)。

```python
connection.execute("BEGIN IMMEDIATE")
try:
    yield connection
    # 通过审核的延迟外键会在这里检查，提交本身也可能失败。
    connection.execute("COMMIT")
except BaseException:
    if connection.in_transaction:
        connection.execute("ROLLBACK")
    raise
```

事务回滚用于撤销本次未完成的写入。备份恢复面向整库快照，项目通过 SQLite 备份接口生成一致副本，并以独立恢复测试检验表结构和数据。相关方法及结果见第 9.5 节。

<a id="heading-33"></a>

### 4.10　CSV 及 JSON 数据组织

CSV 目录交换包由 regions、projects、techniques、sources 四份文件组成。下面是公开样本中真实的项目行。父子实体通过稳定业务编号连接。完整样本的地区、技艺及来源各有一行，故本次成功导入的业务行数为 4。[CSV 样本](../data/samples/csv/projects.csv)

```csv
project_code,project_name,region_code,category,level,description
PRJ-900001,【模拟】双色纸带编排,RGN-900001,传统技艺,县级,课程自编的图案排列练习。
```

JSON 交换包采用相同的业务编号，技艺与来源嵌入所属项目。下面是同一文件中 projects[0].sources[0] 的完整对象。导入时从父对象继承项目编号，查得库内主码后插入来源行。导出时按项目编号分组还原数组。[完整 JSON 样本](../data/samples/json/catalog.json) · [交换模式](../data/schemas/catalog-v1.schema.json)

```json
{"source_type":"simulation","provider":"课程样本组",
 "external_id":"CAT-001","collected_on":"2026-12-18"}
```

CSV 目录交换与 13 表白名单导出是两个用途。JSON v1 交换地区、项目、技艺及来源。JSON v2 增加项目参与和作品元数据，作品按草稿入库。RFC 4180 和 RFC 8259 提供格式参考，项目以版本化模式约束业务字段［10，11］。

<a id="heading-34"></a>

### 4.11　数据转换与 ETL 流程

提取时在同一读事务读取目录，转换时按项目业务编号展开或聚合子记录。装载在写事务中登记批次并创建保存点，依照地区、项目及子项的依赖顺序解析编号。行写入出现异常时回到保存点，诊断与拒收状态保留。合格批次提交后可导出扁平文件或还原嵌套对象。

<a id="heading-35"></a>

### 4.12　数据质量控制

入口检查字段、类型、长度、枚举和编号，数据库再判定重复及父项关系。错误包含对象路径或 CSV 行号。CSV 导出转义可能被表格软件解析的公式前缀，交换读取按配套编码恢复文字。公开导出省略口令哈希。媒体版本登记使用相对路径、扩展名、类别和 16 MiB 上限，实际文件属性可逐件核对。

表 4-3　媒体样本元数据

| 样本 | 类别 | 字节数 | SHA-256 前 12 位 |
| --- | --- | --- | --- |
| grid.png | image | 209 | b4ac65cee525 |
| tone.wav | audio | 8044 | 20b721839088 |
| motion.y4m | video | 9292 | 7cb979d125c6 |
| note.txt | document | 92 | f17b0b725ed7 |

<a id="heading-36"></a>

<!-- report:page-break-before-heading -->

### 4.13　模拟数据生成及统计

固定业务种子为 2026。Medium 和 Large 对主要实体采用 Small 的 8 倍、82 倍配额，地区与 12 个账号复用。通过审核的申请产生许可，触发器产生审计记录。生成先写父实体及参与关系，再批量写作品、活动和授权。业务指纹排除独立生成的账号口令哈希。

表 4-4　三个规模的核心表行数

| 核心关系 | Small | Medium | Large |
| --- | --- | --- | --- |
| region | 15 | 15 | 15 |
| ich_project | 50 | 400 | 4100 |
| inheritor | 100 | 800 | 8200 |
| project_inheritor | 150 | 1200 | 12300 |
| technique | 150 | 1200 | 12300 |
| digital_work | 200 | 1600 | 16400 |
| event | 40 | 320 | 3280 |
| event_project | 80 | 640 | 6560 |
| system_user | 12 | 12 | 12 |
| authorization_application | 100 | 800 | 8200 |
| review_record | 70 | 560 | 5740 |
| license_record | 50 | 400 | 4100 |
| operation_log | 300 | 1840 | 18120 |
| 合计 | 1317 | 9787 | 99327 |

核心规模包含关联表及操作日志，不计扩展台账、SQLite 内部对象或文件字节。固定种子结果用于控制实验条件。目录语料和授权比例均为课程仿真，规模用于运行能力检验。

<a id="heading-37"></a>

## 第五章　核心算法设计与实现

<a id="heading-38"></a>

### 5.1　算法总体设计

本章实现三条只读业务路径。用户可以根据工艺术语、项目名称或创作者发现作品，可以按类型关系回查作品关联，也可以在原有权限范围内检查授权证据。每条路径在 SQLite 读快照中取得业务记录，证据核验在取数后释放快照并读取文件。作品发布、申请、专家终审与发证继续由原服务执行。

表 5-1　三条算法路径的输入与输出

| 算法 | 输入 | 输出 |
| --- | --- | --- |
| 智能检索 | 查询词、作品目录、关联字段、角色、筛选条件、K | 作品、分数、命中字段及贡献、字面或精确查询方式、可用的索引版本 |
| 多实体关联 | 起点类型和主键、关系表、角色、深度与数量上限 | 节点、距离、带关系类型和方向的最短路径、邻近作品 |
| 授权核验 | 申请编号、角色、可选作品版本、UTC 日期及媒体根目录 | 证据节点与边、关系与办理核对、许可有效期、文件复核和审计依据 |

![图 5-1　三条算法路径](report_assets/algorithm_flow.png)

<a id="heading-39"></a>

### 5.2　文本预处理与特征提取

语料以数字作品为排序单位。名称字段包含作品标题与项目名称，技艺字段来自同项目的技艺名称、描述、材料与工序，摘要单独编码，关联字段包括创作者、类别、级别、地区与媒体类型。关联命中表明同项目或编目信息提供了检索线索，作品是否实际呈现某道工序仍可查阅作品说明。文本先做 Unicode NFKC 和大小写折叠，再把标点、空白及其他非字母数字字符转为空格。在每段连续字符内提取 1–2 gram。单字符覆盖短类目和残缺输入，双字符保留“云箔”等短工艺词的局部顺序。该范围适用于当前短标题和混合中文、编号的课程资料。

各字段共用字符处理步骤，保留各自词表。NFKC 将相容字符映射为一致形式，大小写折叠便于混合编号与英文。N-gram 在连续字母数字片段内提取，因此标点和空白不会产生跨边界二元项。

<a id="heading-40"></a>

### 5.3　TF-IDF 算法原理

设 f 为字段，N 为可见语料数，c_{d,t} 为特征在文档中的计数，df_f(t) 是字段中包含特征 t 的文档数。正计数采用对数 TF，以平滑 IDF 降低全库常见字符的影响。查询向量沿用该字段的训练词表及 IDF，词表外字符直接略过［4］。

$$
\mathrm{TF}(t,d)=1+\ln c_{d,t} \qquad (5-1)
$$

$$
\mathrm{IDF}_f(t)=1+\ln\frac{1+N}{1+\mathrm{df}_f(t)} \qquad (5-2)
$$

$$
v_{f,d,t}=\mathrm{TF}(t,d)\cdot\mathrm{IDF}_f(t) \qquad (5-3)
$$

字段索引以特征为键存储非零权重及作品键。构建过程先计数、计算文档频率，再按 L2 范数归一化文档权重，并追加到倒排项。空字段产生零向量。

<a id="heading-41"></a>

### 5.4　余弦相似度及多字段加权检索

$$
\mathrm{sim}_f(q,d)=\frac{v_{f,q}\cdot v_{f,d}}{\|v_{f,q}\|_2\,\|v_{f,d}\|_2} \qquad (5-4)
$$

$$
S(q,d)=\sum_{f}\,w_f\,\mathrm{sim}_f(q,d),\quad \sum_{f} w_f=1 \qquad (5-5)
$$

只在两个向量范数均非零时计算式（5-4），其余字段贡献为零。归一化后只需累加共有倒排项。配置接受四个有限非负权重并做归一化。实际默认向量为（0.35，0.20，0.20，0.25），分别对应名称、技艺、摘要及关联信息。检索卡显示权重与字段余弦的乘积，具体关系可在作品详情复查。

<a id="heading-42"></a>

### 5.5　检索算法实现及复杂度分析

原 SQL 字面基线在作品标题或编号中查连续字符串。单字段基线与加权法使用相同预处理和余弦实现，前者只索引作品标题。完整作品及项目编号走精确路径。主题检索按 SQL 过滤的可见候选保留正分，使用 Top-K 小堆，按分数舍入至十二位小数后降序，同分按作品主键升序。空查询及全零查询返回空结果。

代码摘自 [algorithms/text_vectorizer.py](../algorithms/text_vectorizer.py)

```python
def score(self, query):
    scores = defaultdict(float)
    for term, weight in self._vector(Counter(ngrams(query))).items():
        for key, value in self.postings[term]:
            scores[key] += value * weight
    return {key: min(score, 1.0) for key, score in scores.items()}
```

固定一元与二元特征时，设语料字符数 L、词表大小 V、非零项数 Z，构建时间为 O(L+Z)，常驻空间为 O(V+Z)。设 P 为查询触及的倒排项数量，C 为正分候选量，K 为返回量，评分及 Top-K 时间为 O(P+C log(K+1))，辅助空间为 O(C+K) 加查询特征。HTTP 热路径另计可见范围、缓存版本、数据库回表与响应编码。

<a id="heading-43"></a>

### 5.6　非遗多实体图结构构建

节点键由（实体类型，主键）组成，以区分编号相同的项目和作品。项目与地区、技艺与项目、作品与项目及创作者通过外键组边。项目传承人与活动项目通过桥表组边。地区的父级外键提供层级路径。每条边按正向与反向各放入一个邻接项，保留原关系类型和反向标记。服务先按现有规则筛选项目、作品，然后从所有连接关系中保留两端都可见的边。这样，生成路径时，未公开且超出角色权限的作品不会进入邻接表。

<a id="heading-44"></a>

### 5.7　BFS 关联分析与路径生成

队列按距离分层，入队时标记并记下前驱及到达边。首次发现对应最少边数的一条路径，同层按稳定邻接顺序选择。默认深度为 2、最大为 4。输出只含起点之外的可见节点，并受结果数和深度约束［3］。前驱沿目标回溯，反转后形成正向路径。若邻接图含环，前驱表也承担 visited 集合角色。

设图有 N_g 个节点、E_g 条边。图结构空间与生成基线均为 O(N_g+E_g)，邻接排序另有各节点度数排序成本。BFS 最坏时间 O(N_g+E_g)，队列和前驱 O(N_g)，实际由深度与结果上限截断。R 条路径深至 D 时，输出重建最多为 O(RD)。

<a id="heading-45"></a>

### 5.8　授权证据链构建与核验

证据服务先调用现有授权历史入口。只有当前角色可见的申请才进入核验。服务读取作品所属项目、创作者及项目参与关系，检查角色、撤回与审核状态、审核日期，以及许可是否和审核决定相符。许可状态按 UTC 日期在闭区间内计算，边界日期计为有效。日志以事件类型、对象键、责任人、时间和顺序与预期办理过程核对。通过审批的审计依据包含提交、最终通过及发证。撤回和驳回分别以对应事件终止。

服务返回节点、关系及 catalog、authorization、license_period、audit、license_asset_binding、work_asset 六个核验项。每项同时给出状态与依据。日志有缺项时返回 incomplete。许可经申请关联作品，版本绑定明确给出 unbound。可见性检查委托授权服务，执行证据查询不会改变办理状态。

<a id="heading-46"></a>

### 5.9　数字文件完整性核验

从受控根目录解析登记相对路径，以 64 KiB 分块累积字节并更新 SHA-256［12］。实际类别、字节数与指纹同时一致时标为 matched。缺失、无法读取、未登记及不一致分别报告。文件完整性指向被抽验的版本及字节，授权范围则来自申请与许可。若关联日志 J 条、文件 B 字节，取数后时间为 O(J+B)，额外空间为 O(J+64 KiB)，包括证据结果与分块缓冲。

<a id="heading-47"></a>

### 5.10　核心算法模块的协同机制

检索从可见作品产生候选，关联图从同一目录定位项目、创作者与其他资源，授权申请把选定作品固定为办理目标。许可和日志完成后，证据核验回查数据库快照与当前登记文件。发布及关系变化在同一写事务更新版本键，后续检索或图请求可重新派生。附录 B 给出实际 BFS、Top-K 及证据调用的源代码。

<a id="heading-48"></a>

## 第六章　技术架构与算力设计

<a id="heading-49"></a>

### 6.1　软件运行环境

应用采用 Python 3.12、SQLite 3.37 或更新版本以及依赖清单中的 Flask、Werkzeug、Jinja2 和 Waitress。浏览器使用标准 HTML、CSS 和 JavaScript。正式实验环境与具体版本集中列在第八章。

<a id="heading-50"></a>

### 6.2　系统分层架构

第三章的六层架构在运行时对应浏览器进程、WSGI 线程池、服务调用、Python 核心算法、本机 SQLite 和磁盘目录。并发 HTTP 请求各持自己的连接。发布和专家写入依赖同一 SQLite 的事务协调。展示层负责图和时间线，服务器根据真实结果返回数据。

<a id="heading-51"></a>

### 6.3　算法计算资源需求

冷阶段完整读取可见语料，消耗字符处理、计数、归一化与倒排生成的 CPU 时间。图构建同时读取节点和关系，内存保留邻接及快照键。热阶段主要执行少量短查询、倒排累加或有限邻接遍历，以及 JSON 编码。证据文件按块读取，延迟受文件体积和磁盘缓存影响。

<a id="heading-52"></a>

### 6.4　数据库查询处理机制

SQLite 依据统计及条件选择扫描或索引访问［8］。授权日志查询覆盖 application 与 license 两类目标，(target_type, target_key) 能缩小读取范围。地区与类别索引服务组合过滤。公开分页先按排序获取目标作品 ID，再连接项目与作者，减少页外连接。优化 SQL 的结果等价性及实际计划见第八章。

<a id="heading-53"></a>

### 6.5　CPU 及内存使用

检索索引采用 Python 稀疏字典和倒排项，避免构造大规模稠密向量。图用邻接表跨请求复用。SQLite 页缓存、Python 运行时、索引快照和 Flask 服务均进入进程峰值工作集。局部内存重放只跟踪 Python 新分配，作为不同口径的补充。短 SQL 与 Windows CPU 时钟粒度相近时，CPU 百分比应结合批次时间阅读。

<a id="heading-54"></a>

### 6.6　检索索引与计算效率优化

v7 在目录与账号可见性变化时更新短随机版本标记，触发器更新与业务写入同一事务提交。索引按权限范围及算法区分，最多缓存四份，图缓存按可见范围持有邻接结构。公开落盘索引采用 Gzip JSON Lines，公开索引且版本匹配时可装载。单条写入回滚不会让缓存提前采用未提交的新版本。热索引查询先读版本，再按筛选取候选或回表补齐 Top-K。

<a id="heading-55"></a>

### 6.7　系统部署与运行方式

Windows 运行由虚拟环境、初始化、模拟数据、构建索引和 Waitress 组成。wsgi.py 启动前预热公开索引，app.py 供本地开发。仓库另带 Dockerfile 与持久化目录配置，容量实验使用本机 Windows 和 Waitress。部署命令与计量复现见附录 C 及[部署文档](cpu_deployment.md)［9］。

<a id="heading-56"></a>

## 第七章　系统功能实现

<a id="heading-57"></a>

### 7.1　非遗数字档案管理

项目列表支持地区、类别、名称及分页；项目详情返回参与人、技艺、作品和来源。作品由管理员或有参与关系的传承人维护，按草稿、发布、归档状态管理。发布事件更新公开可见范围。档案编号同时提供跨系统交换和检索定位。

![图 7-1　项目档案列表与筛选](report_assets/stage4/02-catalog.png)

<a id="heading-58"></a>

### 7.2　传承人与技艺管理

传承人资料可记录姓名、机构、级别和简介。管理员维护人员与项目参与角色，技艺使用其所属项目的主键连接。页面把技艺名称、材料与步骤用于详情浏览。作品提交由项目参与名单限定创作者，关系表校验仍在数据库执行。

<a id="heading-59"></a>

### 7.3　智能资源检索

检索页将词、算法、地区、类别、媒体类型、排序与分页送往 /api/search。服务在 Top-K 候选内分页，标题排序也作用于该候选集。命中卡片展示相关分数与主要匹配字段，点开即可进入档案详情。演示按“晴溪云箔档案照片”查询，WRK-000001 排在首位。

![图 7-2　真实检索结果及匹配依据](report_assets/stage4/04-search-results.png)

<a id="heading-60"></a>

### 7.4　多实体关联可视化

关系接口按起点类型、主键、深度和数量返回节点及路径。前端按到达深度分层绘制，点击关系可对照路径中的实体编号。主题相同的作品可通过同项目或创作者关联出现。页面显示的边来自查询 JSON。

![图 7-3　作品起点的可见实体图及路径](report_assets/stage4/05-relations.png)

<a id="heading-61"></a>

### 7.5　多格式数据管理

管理员导入 JSON 或 CSV 目录。成功的 JSON v2 样本写入地区、项目、技艺、来源、参与及作品各一条。异常样本的作品引用不存在的传承人，诊断定位到 works[0]，实际写入为零。管理员随后发布 WRK-920001，普通用户可按“榆影纸纹”搜索，索引版本随之更新。

![图 7-4　数据质量批次与拒收诊断](report_assets/stage4/09-data-quality.png)

![图 7-5　作品发布后进入公开检索](report_assets/stage4/10-import-search.png)

<a id="heading-62"></a>

### 7.6　授权申请与审核

普通用户提交所选作品和使用条款，系统通过数据库约束确认作品已发布并检查期限。专家从待审队列读取同一份申请，填写审核意见。实机样本中 APP-000101 通过后生成 LIC-000051，审批与发证在同一事务内完成。

![图 7-6　专家审核及通过操作](report_assets/stage4/06-expert-review.png)

![图 7-7　许可状态与证据入口](report_assets/stage4/07-license.png)

<a id="heading-63"></a>

### 7.7　授权证据链追溯

界面展示申请提交、专家通过和系统发证三个办理事件，证据卡列出档案关系、有效期和审计状态。已登记的 209 字节样本文件重新计算后与登记指纹一致。签发时的文件版本栏同时显示未记录。

![图 7-8　许可办理时间线和分项核验](report_assets/stage4/08-evidence.png)

<a id="heading-64"></a>

### 7.8　数据统计与综合应用案例

工作台读取 SQL 汇总，返回可见范围内的作品、项目与授权状态。统计模块按地区、年度或申请状态汇总，反映原始行而非页面静态数据。以“主题搜索 → 项目与创作者关联 → 授权申请 → 专家终审 → 证据复核”为首次体验，以“批次治理 → 发布 → 索引刷新”为档案员流程。本章截图由 Edge 在独立 Small SQLite 和真实本机 Flask 服务中采集。[截图源及采集说明](report_assets/stage4/README.md)

![图 7-9　普通用户工作台及实时汇总](report_assets/stage4/01-home.png)

<a id="heading-65"></a>

## 第八章　实验设计与结果分析

<a id="heading-66"></a>

### 8.1　实验环境与数据集

表 8-1　实验环境

| 项目 | 实测环境 |
| --- | --- |
| CPU | Intel(R) Core(TM) Ultra X9 378H，16 个物理核、16 个逻辑处理器 |
| 内存与系统 | 33,873,752,064 字节（31.55 GiB），Windows-11-10.0.26300-SP0（AMD64） |
| 解释器与数据库 | Python 3.12.16，SQLite 3.53.1 |
| 依赖 | Flask 3.1.3，Werkzeug 3.1.9，Waitress 3.0.2。算法使用 Python 标准库与仓库模块 |
| 记录日期 | 2026-12-19（UTC+08:00，各轮原始文件保留环境采集时间） |
| 被测提交 | 030eed0b3cfeed4d45b314b019c806f7acc32e72 |

数据由固定种子 2026 重建。核心业务行数按 13 张原有关系表求和。每个规模进行三轮，每轮由新的 Python 进程与临时 SQLite 数据库执行。同规模三轮的业务内容指纹一致。数据库初始化、生成、索引及整图构建各计时一次，报告三轮中位数。热 SQL、检索、图查询每轮每项预热三次，再计时 30 次。HTTP 混合流量预热三条路由各一次，每个客户端配置每轮发送 30 个请求。预热保留应用及系统缓存，容量实验在同一台机器上顺序执行。首次 API 计时描述应用缓存首次填充，操作系统文件缓存保留。

<a id="heading-67"></a>

### 8.2　评价指标

检索以每条查询的相关性判断为单位。设 r_i 为排序第 i 位的等级，r_i>0 计为正例，R 为该查询全部正例数，k 为首次相关结果的名次。Precision@5 固定以 5 为分母，Recall@10 衡量前十中检出的正例比例。无正例命中时倒数排名计 0。NDCG@10 按降序理想结果的 DCG 归一化。指标对各查询取宏平均［4，5］。

$$
\mathrm{P@5}=\frac{\sum_{i=1}^{5}\mathrm{I}(r_i>0)}{5},\quad \mathrm{R@10}=\frac{\sum_{i=1}^{10}\mathrm{I}(r_i>0)}{R} \qquad (8-1)
$$

$$
\mathrm{RR}=\frac{1}{k},\quad \mathrm{DCG@10}=\sum_{i=1}^{10}\frac{2^{r_i}-1}{\log_2(i+1)} \qquad (8-2)
$$

$$
\mathrm{NDCG@10}=\frac{\mathrm{DCG@10}}{\mathrm{IDCG@10}} \qquad (8-3)
$$

平均延迟为计时样本算术均值。P95 取升序样本第 ⌈0.95n⌉ 项。容量表以每轮各自的均值或 P95 取三轮中位数。吞吐量为完成请求数除以批次墙钟秒数。单核等效 CPU 百分比为进程 CPU 秒除以墙钟秒再乘 100，HTTP 指标同时计入同一进程内的客户端与服务端。进程峰值为 Windows 峰值工作集。Python 操作分配峰值在计时后单独重放并通过 tracemalloc 测量。大小采用二进制 MiB。原始文件保留逐轮样本、参数、执行计划、文件字节数和 CPU 秒数。[容量原始数据与复现说明](../benchmarks/results/stage6/README.md)

<a id="heading-68"></a>

### 8.3　智能检索算法对照实验

实验比较相同访问范围下三种排序策略的有效性与响应成本。Small 数据库向匿名用户公开 140 件作品。48 条任务均衡分布在精确名称、技艺、地区及类别、作品内容、组合意图和关联信息。各类 2 条用于校准、6 条用于测试。划分以查询为单位，两组共享同一公开作品库。

查询和预设目录事实规则在排名前固定，由评测脚本据此生成分级标注。精确任务按业务编号，主题任务按模拟项目与技艺设计，地区与类别按档案字段，内容按生成器定义的主题及媒体类型，创作者按传承人编号判断。满足完整条件计 2 级，满足预先声明的部分条件计 1 级，其余计 0 级。三个方案均使用相同公开候选、相同查询与标注。对照采用原 SQL 字面匹配、作品标题 TF-IDF、多字段 TF-IDF。各候选权重在验证集上的平均 NDCG@10 为 initial 0.8164，balanced 0.8164，associations 0.8851，name 0.8164。测试采用验证集排名最高的 associations，名称、技艺描述、作品摘要和关联信息四字段权重依次为 0.35、0.20、0.20、0.25。所选权重恰与当前默认配置一致。容量实验按默认配置运行。[查询和判定规则](../benchmarks/fixtures/search_queries.json) · [标注与完整排序](../benchmarks/results/stage6/retrieval_quality.json)

耗时使用同进程 Flask 测试客户端，包含响应解析。三个方法各预热 3 次，轮转执行顺序，每条测试查询计时 3 次，逐次验证 API 的前 10 条与排序输出一致。每种方法形成 108 条耗时记录。

表 8-2　检索质量及响应延迟

| 方法 | P@5 | R@10 | MRR | NDCG@10 | 平均 ms | P95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| SQL 字面匹配 | 0.033 | 0.167 | 0.167 | 0.167 | 8.945 | 10.337 |
| 单字段 TF-IDF | 0.406 | 0.619 | 0.625 | 0.598 | 9.468 | 11.078 |
| 多字段 TF-IDF | 0.556 | 0.924 | 0.873 | 0.861 | 10.586 | 12.167 |

![图 8-1　检索质量宏平均对照](report_assets/stage6/01-retrieval-quality.png)

表 8-3　按意图分组的 NDCG@10

| 测试意图（每类 6 条） | SQL 字面匹配 | 单字段 TF-IDF | 多字段 TF-IDF |
| --- | --- | --- | --- |
| 精确名称 | 1.000 | 1.000 | 1.000 |
| 技艺关键词 | 0.000 | 1.000 | 1.000 |
| 地区及类别 | 0.000 | 0.000 | 0.741 |
| 内容描述 | 0.000 | 0.857 | 0.890 |
| 多关键词 | 0.000 | 0.733 | 0.970 |
| 关联信息 | 0.000 | 0.000 | 0.564 |

分组表显示了整体均值的来源。精确名称查询的 SQL 字面基线直接命中。其他意图的短语在原 SQL 匹配字段中的连续重合程度较低。多字段特征将技艺与关联信息纳入评分，因此能召回作品标题单独表达较少的主题和创作者信息。测试结果反映了固定模拟档案和任务定义下的效果。类别内只有六条测试查询，标注属于目录事实判定，部署到真实语料时还需独立人工相关性评价。近似短语本身更容易带来弱相关项，P@5 与 Recall@10 应结合观察。

<a id="heading-69"></a>

### 8.4　关联分析实验

人工图固定 6 个公开节点和 6 条业务边，并含作品、项目与传承人的三角环和 1 件草稿。以公开作品为起点，一跳得到项目和创作者，二跳新增技艺、地区和活动。到地区的边类型依次为 belongs_to_project、located_in。四跳结果仍为 5 个互异节点，超出允许深度的请求返回 HTTP 400。节点、边、路径、去重、过滤及结果上限断言共通过 8/8。[小图原始路径](../benchmarks/results/stage6/graph_correctness.json)

容量实验按各规模实际公开图统计节点和无向业务边，构建包含数据库读取及邻接表生成。热 API 从 work/1 出发，限定 25 个结果。查询深度较大时，结果上限与局部拓扑会共同影响返回量。含 Flask、权限判断和 JSON 输出的 API 延迟不能直接换算为纯 BFS 每节点成本。[逐轮衡量记录](../benchmarks/results/stage6/README.md)

表 8-4　不同规模的图结构与热查询延迟

| 规模 | 节点 | 边 | 构图 ms | 1 跳 P95 ms | 2 跳 P95 ms | 4 跳 P95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| Small | 495 | 722 | 9.780 | 10.270 | 10.104 | 11.538 |
| Medium | 3,855 | 5,692 | 43.634 | 9.860 | 10.514 | 11.692 |
| Large | 39,375 | 58,232 | 805.316 | 11.221 | 11.969 | 11.969 |

<a id="heading-70"></a>

### 8.5　授权证据链核验实验

验证目标是核对真实审核流程产生的事实，并检查证据缺项时的分项反馈。使用独立模拟库在 API 内提交、驳回和审核三笔申请，引入固定相对核验日期并在临时媒体目录控制文件状态。通过数为 10/10。[授权证据原始响应](../benchmarks/results/stage6/provenance_cases.json)

表 8-5　授权证据核验实际状态

| 场景 | 实测 |
| --- | --- |
| 待审、驳回 | not_issued、not_issued |
| 完整授权流程 | 目录关系、授权关系及审计均 verified，许可 active |
| 未生效、过期 | not_yet_valid、expired |
| 指纹一致、内容变更、文件缺失 | matched、mismatch、missing |
| 缺失提交日志、非记录归属用户 | incomplete、HTTP 404 |
| 历史许可与文件版本 | 许可为 unbound。未登记文件为 unregistered |

许可状态以给定日期核验，文件状态以受控目录中的登记值和实际散列核验。证据接口分别表达文件完整性与授予范围。只记录作品关联的历史许可保持版本未绑定状态。

<a id="heading-71"></a>

### 8.6　数据质量及数据转换实验

对公开课程样本执行 JSON 初次导入、CSV 回导及再导出 JSON，随后从数据库独立核对完整性、外键、编号与导出行数。故障样本包含重复业务编号、缺必填项、错误类型、无效枚举、缺少引用地区和错误 CSV 头。记录成功批数、异常批次写入量和对象相等性。数据诊断统计见下表。[质量检查原始记录](../benchmarks/results/stage6/quality_cases.json)

表 8-6　数据质量与数据转换实测

| 项目 | 实测结果 |
| --- | --- |
| 合格 JSON 与 CSV | 2/2 批成功，每批写入 4 条规范化记录 |
| 全批次接收率（含异常输入） | 2/8，25% |
| 预置异常 | 6 批拒收，每批写入 0 行 |
| 完整性与外键 | PRAGMA integrity_check 为 ok，外键异常 0 条 |
| 业务编号与来源 | 重复项目编号组 0 组，数据库保留来源记录 1 条 |
| 嵌套 JSON 往返 | JSON 规范化入库 → CSV → 新关系库 → 嵌套 JSON，完整对象逐字段相同 |
| 普通 CSV 导出 | 13 张核心表，导出合计 3 行，与逐表数据库计数相同 |

合格样本和故障样本分别统计。全批次接收率受到预置故障占比控制，用于核对本次实验构造。业务质量的主要证据是异常原子拒收、合格样本完整恢复与关系约束检查。

<a id="heading-72"></a>

### 8.7　数据库查询性能实验

SQL 对照将同一数据库复制后，仅在对照副本移除 v7 三个复合索引。两库都执行 VACUUM 和 ANALYZE。分页同时比较原 JOIN 后分页与先取页内 ID 再 JOIN 的重写，体现这两项变更的合计效果。过滤及授权参数固定，授权使用真实已签发记录。每一组计时前比较有序结果。Large 授权日志原计划为 SCAN operation_log，启用索引后为 MULTI-INDEX OR、INDEX 1、SEARCH operation_log USING INDEX idx_log_target (target_type=? AND target_key=?)、INDEX 2、SEARCH operation_log USING INDEX idx_log_target (target_type=? AND target_key=?)、USE TEMP B-TREE FOR ORDER BY。深分页在两方案中都保留 OFFSET，重写减少页外 JOIN，索引覆盖情况和临时排序均可从计划文件复核。地区筛选或桥表查询属于短 SQL，尾延迟波动可接近计时成本。

表 8-7　SQL 优化前后 P95

| SQL 操作 | Small 前 / 后 ms | Medium 前 / 后 ms | Large 前 / 后 ms |
| --- | --- | --- | --- |
| 授权历史 | 0.0634 / 0.1248 | 0.3739 / 0.0331 | 2.6426 / 0.0308 |
| 地区与类别 | 0.0092 / 0.0077 | 0.0202 / 0.0104 | 0.0674 / 0.0257 |
| 多表 JOIN | 0.0148 / 0.0135 | 0.0325 / 0.0246 | 0.3248 / 0.1498 |
| 公开作品分页 | 0.2199 / 0.3241 | 0.5589 / 0.3296 | 10.6997 / 0.4341 |
| 事件与传承人桥表 | 0.0194 / 0.0191 | 0.0194 / 0.0204 | 0.0208 / 0.0209 |

Large 的授权日志 P95 由 2.6426 ms 降至 0.0308 ms。公开分页在 Small 由 0.2199 ms 增至 0.3241 ms，在 Large 由 10.6997 ms 降至 0.4341 ms。两种分页策略的开销受候选规模和跳过的行数影响。Large 的桥表查询仍约为 0.02 ms。

![图 8-2　Large 主要 SQL 路径优化前后 P95](report_assets/stage6/03-index-comparison.png)

<a id="heading-73"></a>

### 8.8　计算资源消耗与并发实验

各规模使用同一部署方式和查询参数规则。规模表记录初始化、合成业务数据与构建压缩索引的三轮中位数。检索采用查询词“云箔”并取 Top-10。图查询采用第 8.3 节口径。Large 三种热检索的 P95 中位数依次为 11.089、15.713、24.618 ms。加权方法首次从压缩索引装载并响应的中位数为 4,114.026 ms，单字段首次构建并响应为 734.041 ms。装载与临时构建的工作量和索引结构各有不同，热与首次请求分开报告。

表 8-8　各规模初始化、生成及文件大小

| 规模 | 业务行 | 公开作品 | 初始化 ms | 生成 s | 索引构建 s | 主库 MiB | 索引 MiB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Small | 1,317 | 140 | 22.82 | 3.569 | 0.277 | 0.46 | 0.09 |
| Medium | 9,787 | 1,120 | 24.77 | 4.096 | 2.395 | 2.11 | 0.95 |
| Large | 99,327 | 11,480 | 22.80 | 18.421 | 37.195 | 19.00 | 19.87 |

![图 8-3　三种方法随业务规模变化的热检索 P95](report_assets/stage6/02-query-scale.png)

下面分别给出全进程峰值工作集与计时外重放得到的局部 Python 分配峰值。工作集覆盖 SQLite、索引、关系图、Web 和运行时所用的常驻页。按规模比较使用相同独立进程流程。结果反映本机单进程实验的容量，不能直接外推到多个 WSGI 进程共享或复制缓存时的内存。

表 8-9　进程峰值工作集与 Python 分配峰值

| 规模 | 峰值工作集 MiB（最小 / 中位 / 最大） | 加权检索操作分配峰值 MiB | 图查询 4 跳操作分配峰值 MiB |
| --- | --- | --- | --- |
| Small | 74.82 / 74.90 / 75.01 | 0.04 | 0.15 |
| Medium | 114.69 / 114.74 / 114.81 | 0.09 | 0.14 |
| Large | 673.82 / 673.97 / 674.31 | 1.18 | 0.15 |

![图 8-4　三轮进程峰值工作集范围](report_assets/stage6/04-memory-scale.png)

并发实验在本机回环启动 4 线程 Waitress，按搜索、关系和作品列表顺序均匀交错发送请求，分别配置 1、4、8 并发客户端。三轮均保留全部样本。不同接口共享线程池与 CPU。吞吐量同时受数据规模、路由成本与客户端排队影响。该结果描述短批次暖缓存、匿名读取场景，公网传输与写入竞争需单独测量。

表 8-10　同机并发响应及吞吐

| 规模 | 客户端 | 平均 ms | P95 ms | 请求/秒 | 单核等效 CPU % |
| --- | --- | --- | --- | --- | --- |
| Small | 1 | 24.93 | 34.11 | 40.04 | 136.58 |
| Small | 4 | 29.49 | 47.36 | 126.47 | 293.54 |
| Small | 8 | 45.52 | 76.12 | 158.87 | 311.76 |
| Medium | 1 | 25.63 | 35.73 | 38.93 | 131.81 |
| Medium | 4 | 28.53 | 50.43 | 131.34 | 253.11 |
| Medium | 8 | 45.91 | 71.87 | 157.07 | 310.94 |
| Large | 1 | 28.36 | 43.36 | 35.20 | 135.22 |
| Large | 4 | 41.33 | 67.29 | 93.85 | 269.74 |
| Large | 8 | 79.83 | 117.86 | 91.06 | 270.32 |

Large 从 4 增至 8 个客户端时，吞吐中位数由 93.85 变为 91.06 请求/秒，P95 中位数由 67.29 增至 117.86 ms。本组并发配置中，增加客户端主要拉长了响应尾部。

![图 8-5　并发配置下的混合接口 P95](report_assets/stage6/05-http-concurrency.png)

<a id="heading-74"></a>

### 8.9　综合实验结果分析

在与权重校准分开的 36 条测试查询中，加权方法的 NDCG@10 较标题单字段高 0.263，主要差距来自地区、类别及创作者相关意图，精确名称的三种方法均可直接定位。Large 首次装载与热请求之间有显著时延差，结合磁盘大小和工作集应独立安排启动准备。在 4 至 8 客户端的 Large 观察中，加入更多并发带来排队和较高尾延迟。较小数据上的深分页可能更适合原 SQL，使用更复杂的执行计划应以分规模数据为依据。受控案例验证文件与许可分别核验的可判定性。课程模拟语料和回环压测限定了外推的范围。

<a id="heading-75"></a>

## 第九章　系统测试

<a id="heading-76"></a>

### 9.1　测试环境及方案

测试目标是核对数据库约束、权限与业务事务在跨层调用时保持一致。环境与被测提交沿用第 8.1 节。自动化测试为每个测试夹具创建独立 SQLite 库，校验迁移、关系完整性、视图、索引、触发器、事务并发、备份恢复、CSV/JSON、文件管理、检索、图、证据、API 和权限。新增用例对宏平均的基础指标、等级折扣、完整排名倒数和固定标注划分作独立核对。[测试逐项输出](../benchmarks/results/stage6/system_tests.json)

<a id="heading-77"></a>

### 9.2　数据库及完整性测试

数据库用例覆盖创建、重复初始化和增量迁移，验证复合外键、STRICT 类型、唯一约束、视图聚合及授权触发器。非法项目—创作者组合必须拒绝。导入失败时检查业务表及批次诊断，旧记录可在迁移后继续查询。[约束与视图测试](../tests/test_constraints.py) · [数据治理测试](../tests/test_data_governance.py)

<a id="heading-78"></a>

### 9.3　算法功能测试

文本用例覆盖中文输入、空文本、词表外特征、权重及分页。图用例校验环、路径顺序、深度与隐藏草稿。授权用例校验许可日期边界、历史日志缺项及文件更改。指标附加测试核对固定分母、分级折扣、排序倒数和验证集划分。[算法测试](../tests/test_archive_algorithms.py) · [指标测试](../tests/test_evaluation_metrics.py)

<a id="heading-79"></a>

### 9.4　系统接口及权限测试

Flask 客户端分别以匿名、管理员、传承人、专家及普通用户测试角色、归属和 CSRF。普通用户不能导入目录或登记文件，授权查询只受理具有角色及归属权限的记录。验证接口分页、错误状态和关闭请求连接，传承人作品与项目归属仍由服务与数据库双重保护。[Web 集成测试](../tests/test_web_integration.py)

<a id="heading-80"></a>

### 9.5　事务、并发及备份恢复测试

并发专家终审测试验证一次成功后另一写者看到既定结果。许可约束失败时确认审核、许可与日志均未留下部分数据。WAL 读快照测试在独立连接写入时检查隔离。备份恢复采用 SQLite 备份接口并核对恢复后的结构、内容与约束。[事务测试](../tests/test_transactions.py) · [备份测试](../tests/test_backup.py)

<a id="heading-81"></a>

### 9.6　系统端到端测试

浏览器测试经本机回环 HTTP 访问 Flask。Playwright 依次验证用户检索与申请、专家审核与证据展示，以及管理员导入、异常回滚、发布与索引刷新。浏览器同时检查角色可见范围及页面脚本错误。脚本在运行结束后关闭服务并移除临时目录。[浏览器脚本](../scripts/verify_web_workflows.cjs) · [本轮浏览器实测](../benchmarks/results/stage6/browser.json)

浏览器生成模拟申请 APP-000101 和许可 LIC-000051。已登记文件核验为 matched。管理员发布 WRK-920001 后，普通用户能检索到新档案，索引版本发生变化。授权申请未经完整事务处理前无法获得许可。实验还验证了非归属账户访问的拒绝响应和导入畸形数据时的批次原子性。以成功回写、拒绝访问、数据保持和状态转换为通过标准。

<a id="heading-82"></a>

### 9.7　测试结果汇总

表 9-1　系统测试结果汇总

| 验证项目 | 实际结果 | 执行口径 |
| --- | --- | --- |
| Python 全量发现 | 85 项，85 通过 | 0 失败，0 异常，0 跳过，111.472 秒 |
| 浏览器业务场景 | 3 个通过 | Playwright 1.62.1、Edge 159.0.4402.55，实机页面与 API 断言 |
| 人工图断言 | 8/8 | 独立小型关系库 |
| 证据链断言 | 10/10 | 真实提交、专家审核与受控故障注入 |
| 质量与转换断言 | 11/11 | 原始样本、可控异常与回导 |
| 检索对照与容量执行 | 324 次检索计时，9 个进程轮次 | 检索 top-10 与离线排序比较，SQL 前后逐行比较 |

自动化用例、受控专项断言和浏览器场景各按自己的执行口径计数。结果 JSON 保留每条用例的持续时间和状态，容量 JSON 保留每轮参数、查询计划与原始时延。[测试报告](test_report.md) · [本轮原始数据](../benchmarks/results/stage6/README.md)

<a id="heading-83"></a>

## 第十章　总结

<a id="heading-84"></a>

### 10.1　项目建设成果

完成了保留关系数据库约束的档案管理、智能检索、类型关系浏览、多格式目录治理和授权证据复核。三个公开容量等级可由脚本独立重建，性能与功能试验记录可通过原始 CSV 和 JSON 查证。报告将真实页面、算法原理及授权事务贯通到综合业务案例。

<a id="heading-85"></a>

### 10.2　项目技术特色

使用关系模型保证项目—创作者配对及审核—许可提交的不变量，再以稀疏 TF-IDF 与类型图从同一目录派生用户可解释输出。媒体证据采用按版本登记与分块复核，授权证据按链路事实和角色范围决策。系统通过短版本键和局部数据库回表控制重复开销，将索引成本与业务可见性演进结合。

<a id="heading-86"></a>

### 10.3　项目应用价值

档案人员可以在接收目录时定位质量问题，研究者和设计师可按主题发现作品与相关人员，审核人员可按单项材料复核许可。对于真实部署，可使用相同的关系、算法与指标框架建立独立标注库，并在具体保护机构的作品访问范围和授权规则下验证。历史文件签发版本需由实际绑定业务资料支撑。

<a id="heading-87"></a>

## 参考文献

［1］UNESCO. Convention for the Safeguarding of the Intangible Cultural Heritage［S/OL］. 2003. [公约正文](https://www.unesco.org/en/legal-affairs/convention-safeguarding-intangible-cultural-heritage)

［2］王珊，杜小勇，陈红. 数据库系统概论［M］. 第6版. 北京：高等教育出版社，2023. [出版社书目](https://www.hep.com.cn/book/show/20b7ac48-44d7-47f4-b331-86fce9855217)

［3］严蔚敏，吴伟民. 数据结构（C语言版）［M］. 第2版. 北京：清华大学出版社，2025. [出版社书目](https://www.tup.tsinghua.edu.cn/booksCenter/book_10848801.html)

［4］MANNING C D, RAGHAVAN P, SCHÜTZE H. Introduction to Information Retrieval［M］. Cambridge University Press, 2008. [在线教材](https://nlp.stanford.edu/IR-book/information-retrieval-book.html)

［5］JÄRVELIN K, KEKÄLÄINEN J. Cumulated gain-based evaluation of IR techniques［J］. ACM Transactions on Information Systems, 2002, 20(4): 422–446. DOI 10.1145/582415.582418. [出版记录](https://researchportal.tuni.fi/en/publications/cumulated-gain-based-evaluation-of-ir-techniques/)

［6］SQLITE. SQLite Foreign Key Support［EB/OL］. [官方文档](https://www.sqlite.org/foreignkeys.html)

［7］SQLITE. Write-Ahead Logging［EB/OL］. [官方文档](https://www.sqlite.org/wal.html)

［8］SQLITE. EXPLAIN QUERY PLAN［EB/OL］. [官方文档](https://www.sqlite.org/eqp.html)

［9］PALLETS. Flask Documentation: Waitress［EB/OL］. [官方文档](https://flask.palletsprojects.com/en/stable/deploying/waitress/)

［10］SHAFRANOVICH Y. Common Format and MIME Type for Comma-Separated Values (CSV) Files［S/OL］. RFC 4180, 2005. [RFC Editor](https://www.rfc-editor.org/rfc/rfc4180)

［11］BRAY T. The JavaScript Object Notation (JSON) Data Interchange Format［S/OL］. RFC 8259, 2017. [RFC Editor](https://www.rfc-editor.org/rfc/rfc8259)

［12］NIST. Secure Hash Standard (SHS)［S/OL］. FIPS PUB 180-4, 2015. [标准页面](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)

<a id="heading-88"></a>

## 附录 A　核心关系模式及数据库字段

<a id="heading-89"></a>

### A.1　业务关系字段及主码

字段由新库的 PRAGMA table_xinfo 提取。I 为 INTEGER，T 为 TEXT，括号内为主码分量序号，† 为生成列。可空规则、业务值域和默认值见[数据字典](data_dictionary.md)。

表 A-1　档案域关系字段

| 关系 | 档案字段与类型 |
| --- | --- |
| region | `region_id` I(1)、`region_code` T、`region_name` T、`region_level` T、`parent_id` I |
| ich_project | `project_id` I(1)、`project_code` T、`project_name` T、`region_id` I、`category` T、`level` T、`description` T |
| inheritor | `inheritor_id` I(1)、`inheritor_code` T、`full_name` T、`biography` T、`inheritor_level` T、`organization` T |
| project_inheritor | `project_id` I(1)、`inheritor_id` I(2)、`participation_role` T |
| technique | `technique_id` I(1)、`technique_code` T、`project_id` I、`technique_name` T、`description` T、`materials` T、`process_steps` T |
| digital_work | `work_id` I(1)、`work_code` T、`project_id` I、`creator_id` I、`title` T、`media_type` T、`summary` T、`storage_path` T、`archive_status` T、`uploaded_at` T、`created_on` T |
| event | `event_id` I(1)、`event_code` T、`event_name` T、`event_type` T、`venue` T、`starts_at` T、`ends_at` T、`description` T |
| event_project | `event_id` I(1)、`project_id` I(2) |

表 A-2　授权域关系字段

| 关系 | 授权字段与类型 |
| --- | --- |
| system_user | `user_id` I(1)、`username` T、`password_hash` T、`role` T、`inheritor_id` I、`is_active` I、`created_at` T |
| authorization_application | `application_id` I(1)、`application_no` T、`applicant_id` I、`work_id` I、`purpose` T、`usage_scope` T、`requested_start_on` T、`requested_end_on` T、`submitted_at` T、`withdrawn_at` T |
| review_record | `application_id` I(1)、`reviewer_id` I、`decision` T、`review_note` T、`reviewed_at` T、`required_license_application_id` I† |
| license_record | `license_id` I(1)、`application_id` I、`license_no` T、`valid_from` T、`valid_until` T、`issued_at` T |
| operation_log | `log_id` I(1)、`actor_id` I、`action` T、`target_type` T、`target_key` T、`detail` T、`occurred_at` T |

表 A-3　治理与运行元数据字段

| 关系 | 治理字段与类型 |
| --- | --- |
| project_source | `source_id` I(1)、`project_id` I、`batch_id` I、`source_type` T、`provider` T、`external_id` T、`collected_on` T |
| work_asset | `asset_id` I(1)、`work_id` I、`version` I、`relative_path` T、`media_type` T、`byte_size` I、`sha256` T、`registered_at` T |
| import_batch | `batch_id` I(1)、`source_file` T、`format` T、`imported_at` T、`status` T、`inserted_rows` I、`quality_result` T |
| archive_revision | `id` I(1)、`catalog` T、`visibility` T |

<a id="heading-90"></a>

### A.2　核心关系参照

表 A-4　关键外键及业务语义

| 引用方 | 被引用方与连接语义 |
| --- | --- |
| ich_project 和 region | 项目关联地区，地区的 parent_id 引用上级地区 |
| project_inheritor、event_project | 各用双外键，联合主码识别参与或活动关联 |
| digital_work | 引用项目、创作者和对应 (project_id, creator_id) 项目参与组合 |
| authorization_application | 引用角色为普通用户的申请者及已发布的作品 |
| review_record、license_record | 审核共享申请主码，角色为专家。许可申请外码唯一，批准审核延迟引用同申请许可 |
| project_source 和 work_asset | 来源指向项目与批次，媒体按同作品、版本识别，并约束媒体类别 |
| operation_log | 责任人可空并引用账号，目标按类型与对象键识别 |

<a id="heading-91"></a>

### A.3　视图与复合索引查阅

视图定义见 [sql/03_views.sql](../sql/03_views.sql)。v7 的 idx_log_target、idx_project_region_category 和 idx_work_public_order 见 [sql/11_cpu_query_paths.sql](../sql/11_cpu_query_paths.sql)。唯一约束可能由 SQLite 自动创建内部索引，正文索引统计按显式 DDL 对象计。

<a id="heading-92"></a>

## 附录 B　核心算法伪代码及关键代码

<a id="heading-93"></a>

### B.1　检索过程

```text
根据快照取得可见目录、筛选条件、Top-K 和字段权重
若查询为业务编号，走精确查询
否则查询各字段稀疏索引，累加候选作品的字段分数
按总分与作品主键做稳定 Top-K，回表补齐公开字段
```

代码摘自 [algorithms/retrieval.py](../algorithms/retrieval.py)

```python
def _top(by_id, limit):
    ranked = ((key, sum(parts.values()), parts) for key, parts in by_id.items())
    return nsmallest(limit, ranked, key=lambda hit: (-round(hit[1], 12), hit[0]))
```

<a id="heading-94"></a>

### B.2　多实体广度优先遍历

将可见起点入队，第一次遇到邻居时登记前驱。在深度和候选上限内逐层扩展。目标出队后沿前驱回溯路径并反转。

代码摘自 [algorithms/graph_traversal.py](../algorithms/graph_traversal.py)

```python
def traverse(graph, start, depth, limit):
    if start not in graph:
        return
    parents = {start: None}
    queue = deque([(start, 0)])
    emitted = 0
    while queue:
        source, distance = queue.popleft()
        if distance:
            yield source, distance, path_to(parents, source)
            emitted += 1
            if emitted == limit:
                return
        if distance < depth and len(parents) <= limit:
            for arc in graph[source]:
                if arc.target not in parents:
                    parents[arc.target] = source, arc
                    queue.append((arc.target, distance + 1))
                    if len(parents) > limit:
                        break
```

<a id="heading-95"></a>

### B.3　证据读取与文件核验

先检查申请可见性，在读快照内提取申请、审核、许可、日志及资产信息。快照关闭后读取外部文件，并将复核结果补入结构化证据。

代码摘自 [services/provenance_service.py](../services/provenance_service.py)

```python
def evidence(db, actor, application_id, media_root, version=None, today=None):
    with read_snapshot(db):
        data, asset = evidence_snapshot(db, actor, application_id, version, today)
    data["checks"]["work_asset"] = asset_check(asset, media_root, version)
    return data
```

核心证据的日期与事件顺序判定见 [algorithms/provenance_verifier.py](../algorithms/provenance_verifier.py)。媒体根目录、分块读与摘要逻辑见 [scripts/media_assets.py](../scripts/media_assets.py)。

<a id="heading-96"></a>

## 附录 C　系统运行及复现实验说明

<a id="heading-97"></a>

### C.1　初始化、索引与启动

以下命令从仓库根目录在 Windows PowerShell 中执行。新库使用本地实例目录，演示凭据从生成脚本提示的本机文件读取。已有业务库只执行初始化迁移。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/init_db.py
.\.venv\Scripts\python.exe scripts/seed_data.py --size small
.\.venv\Scripts\python.exe scripts/build_search_index.py
$env:HERITAGE_INDEX_FILE=(Resolve-Path 'instance/public-search.json.gz').Path
.\.venv\Scripts\python.exe wsgi.py --host 127.0.0.1 --port 5000 --threads 4
```

<a id="heading-98"></a>

### C.2　复现实验及全量测试

激活或直接指定已安装依赖的 Python 解释器。检索和容量产物写入独立目录。正式实验每个规模依次运行三轮，每个热工作负载按 30 个样本计时。

```powershell
$out = 'benchmarks/results/local-stage6'
python -m benchmarks.stage6_search --output $out --rounds 3
python -m benchmarks.stage6_cases --output $out
foreach ($round in 1..3) {
    foreach ($scale in @('small','medium','large')) {
        $path = "$out/capacity-$scale-$round.json"
        python -m benchmarks.stage6_capacity --size $scale --round $round --samples 30 --output $path
    }
}
python -m benchmarks.stage6_system --output $out
```

<a id="heading-99"></a>

### C.3　浏览器与图表

浏览器脚本由 Node 和 Playwright 运行，HERITAGE_TEST_PYTHON 可指定 Python，HERITAGE_TEST_BROWSER 可指定 Edge。执行 node scripts/verify_web_workflows.cjs 检查三个业务流程。传入截图输出目录可采集文件。图表使用 Pillow 与中文字体，运行 python -m benchmarks.stage6_charts，通过 --results、--assets、--font 指定原始数据、图片目录和字体。[实验复现说明](../benchmarks/results/stage6/README.md)

<a id="heading-100"></a>

## 附录 D　课程知识点对应关系

表 D-1　课程知识点与系统实现

| 课程 | 原理 | 项目中的实现与验收 |
| --- | --- | --- |
| 数据库系统概论 | E-R、基数、候选码、函数依赖及规范化 | 项目—传承人桥表、作品复合外码和受约束的媒体类别 |
| 数据库系统概论 | SQL 查询、视图、索引、事务与并发 | 状态派生视图、EXPLAIN QUERY PLAN、延迟外键、WAL 和并发回归 |
| 数据结构 | 散列表、稀疏倒排、堆、邻接表、队列和 BFS | 特征非零项、Top-K、最少关系跳数及路径重建 |
| 人工智能 | 特征表示、相似性度量、排序及误差评测 | TF-IDF、余弦、字段加权、目录事实规则标注与验证集选择 |
| 软件工程 | 分层、集成、权限测试及复现 | Flask 服务边界、浏览器流程、版本化迁移、原始数据追踪 |
