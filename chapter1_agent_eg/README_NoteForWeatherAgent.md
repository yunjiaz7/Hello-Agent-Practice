# **智能旅行助手 Agent 核心笔记**

本文档详细拆解了"智能旅行助手"Agent 的工作原理、关键依赖以及核心代码逻辑。

## **1. 依赖服务：Tavily API**

* Tavily 是什么？  
  Tavily 是一个专为 AI Agent 和 RAG (Retrieval-Augmented Generation) 应用设计的搜索引擎 API 服务。它返回的结果比传统搜索更干净、更直接，非常适合作为 Agent 的工具。  
* 获取 API Key:  
  你需要在 Tavily 官网上注册并获取你的 API 密钥：  
  https://app.tavily.com/home  
* 在代码中使用:  
  本项目通过 os.environ['TAVILY_API_KEY'] = "Your-Key-Here" 将其设置为环境变量，供 get_attraction 工具函数调用。

## **2. 依赖服务：LLM API**

要运行此 Agent，你需要一个兼容 OpenAI 接口的大语言模型 (LLM) 服务。你需要配置三个关键信息：

1. **API_KEY**: 你的个人 API 密钥，用于身份验证。  
2. **BASE_URL**: LLM 服务的 API 入口地址。  
3. **MODEL_ID**: 你希望调用的具体模型名称 (例如 Qwen/Qwen3-Next-80B-A3B-Instruct)。  
* 参考指南:  
  关于如何获取这些凭证（以 ModelScope 灵积服务为例），可以参考这篇设置指南：  
  https://datawhalechina.github.io/handy-multi-agent/#/chapter1/1.2.api-setup

## **3. 核心逻辑：为什么需要 for 循环？**

将代码包裹在一个 for i in range(5): 循环中，是实现 AI Agent (智能体) 的核心逻辑。

这个 for 循环就是它的"**思考-行动循环**" (Reasoning-Acting Loop)。

只调用一次 LLM 无法解决复杂问题，尤其是当问题需要与外部世界（如工具、API、数据库）交互时。这个 Agent 的设计（也称为 ReAct 模式）就是为了解决这个问题。

这个循环模拟了人类解决问题的过程：

1. **思考 (Thought)**: LLM 分析当前情况和历史，制定下一步计划。  
2. **采取行动 (Action)**: LLM 决定调用一个工具（如 get_weather）或 finish。  
3. **观察结果 (Observation)**: 代码执行这个 Action（调用工具函数），并将返回的结果（如天气预报）记录下来。  
4. **根据新结果，进行下一轮思考 (Repeat)**: 循环进入下一步，LLM 会看到上一步的"观察结果"，并在此基础上进行新的"思考"和"行动"。

range(5) 中的 5 是一个**安全限制**，防止 Agent 陷入无限循环（例如反复调用同一个工具而无法得出结论），从而避免浪费时间和 API 费用。

## **4. 核心逻辑：处理 LLM 的输出**

### **4.1. "系统提示" (System Prompt)**

我们通过 AGENT_SYSTEM_PROMPT 来"教导"LLM 如何成为一个合格的 Agent。这个 Prompt 至关重要，它定义了 LLM 的**角色、可用工具、行动格式**以及**何时应该结束任务**。

```
AGENT_SYSTEM_PROMPT = """
你是一个智能旅行助手。你的任务是分析用户的请求，并使用可用工具一步步地解决问题。

# 可用工具:
- `get_weather(city: str)`: 查询指定城市的实时天气。
- `get_attraction(city: str, weather: str)`: 根据城市和天气搜索推荐的旅游景点。

# 行动格式:
你的回答必须严格遵循以下格式。首先是你的思考过程，然后是你要执行的具体行动，每次回复只输出一对Thought-Action：
Thought: [这里是你的思考过程和下一步计划]
Action: [这里是你要调用的工具，格式为 function_name(arg_name="arg_value")]

# 任务完成:
当你收集到足够的信息，能够回答用户的最终问题时，你必须在`Action:`字段后使用 `finish(answer="...")` 来输出最终答案。

请开始吧！
"""
```

### **4.2. 对 LLM 输出的"截断"处理**

**问题：** 有些 LLM 可能会"想得太快"，一次性输出好几轮的 Thought-Action 对，这会扰乱 Agent "一步一步"执行的逻辑。

**解决方案：** 我们使用正则表达式来"截断"LLM 的输出，确保每次循环只处理一个 Thought-Action 对。

```python
# 核心正则表达式
match = re.search(
    r'(Thought:.*?Action:.*?)(?=\n\s*(?:Thought:|Action:|Observation:)|\Z)', 
    llm_output, 
    re.DOTALL
)
```

**正则表达式 (regex) 详解：**

1. **r'(Thought:.\*?Action:.\*?)'**:  
   * 这是要**捕获**的主体内容。  
   * 它匹配从 Thought: 开始，到 Action: 结束的整个文本块。  
   * .\*? 是一种"非贪婪"匹配，意味着它会匹配尽可能少的字符。  
2. **(?= ... )**:  
   * 这是一个**"前瞻断言" (Lookahead)**，它定义了**停止匹配**的边界，但**不包含在匹配结果中**。  
   * \\n\\s\*(?:Thought:|Action:|Observation:)：匹配任意一个"新的"Thought:、Action: 或 Observation: 标签（它们前面可以有换行符 \\n 和空格 \\s\*）。  
   * |\\Z：或者 (|) 匹配到字符串的末尾 (\\Z)。

**大白话解释：**

"请抓取第一个完整的 Thought-Action 块。一旦你看到下一个 Thought:、Action: 或 Observation: 标签，就立刻停手。"

如果截断后的 truncated 内容与原始 llm_output 不同，代码就会用这个干净的 truncated 版本覆盖 llm_output，从而保证后续的解析代码（Section 3.3）只处理一个行动。

## **5. 核心逻辑：解析并执行行动 (Section 3.3)**

这部分代码是 Agent 的"手"，负责将 LLM 的文本"指令"转换成真实的 Python 函数调用。

**假设 action_str 是:** get_attraction(city="北京", weather="晴朗")

1. **检查 finish**:  
   * if action_str.startswith("finish"):  
   * 首先检查是否是特殊的"结束"指令。如果是，就提取答案并 break 循环。  
2. **提取工具名称 (Tool Name)**:  
   * tool_name = re.search(r"(\w+)\(", action_str).group(1)  
   * 匹配左括号 ( 前的单词 (\\w+)。  
   * **结果:** tool_name = "get_attraction"  
3. **提取参数字符串 (Args String)**:  
   * args_str = re.search(r"\((.*)\)", action_str).group(1)  
   * 匹配括号 () 内的所有内容。  
   * **结果:** args_str = city="北京", weather="晴朗"  
4. **将参数转换为字典 (kwargs)**:  
   * kwargs = dict(re.findall(r'(\w+)="([^"]*)"', args_str))  
   * 查找所有 key="value" 格式的配对。  
   * **结果:** kwargs = {'city': '北京', 'weather': '晴朗'}  
5. **查找并执行工具**:  
   * observation = available_tools[tool_name](\*\*kwargs)  
   * available_tools[tool_name]：从 available_tools 字典中查找到 "get_attraction" 对应的 Python 函数。  
   * (\*\*kwargs)：Python 的关键字参数解包。这一步等同于执行：  
     get_attraction(city="北京", weather="晴朗")  
   * 函数的返回值（例如搜索到的景点信息）被保存在 observation 变量中。  
6. **错误处理**:  
   * if tool_name in available_tools: ... else: ...  
   * 这是一个关键的**防御机制**。如果 LLM "幻想"了一个不存在的工具（比如 search_sports），else 分支会捕获这个错误，将 observation 设为一条错误消息。

## **6. 核心逻辑：每轮循环之间的推理融合 (Section 3.4)**

这是 Agent "**记忆**"的关键，它解释了上一轮的"结果"如何影响下一轮的"思考"。

**prompt_history 列表就是 Agent 的短期记忆。**

1. **格式化结果**:  
   * observation_str = f"Observation: {observation}"  
   * 将 observation（工具的返回值）包装成一个带 Observation: 标签的字符串。这个标签告诉 LLM："这是你上一步行动后，外部世界给你的反馈。"  
2. **记录到历史 (融合点)**:  
   * prompt_history.append(observation_str)  
   * 将这条 Observation: 字符串**追加**到 prompt_history 记忆列表的末尾。

**融合的过程：**

当 for 循环进入**下一轮**时：

* **(Section 3.1) 构建 Prompt**:  
  * full_prompt = "\\n".join(prompt_history)  
  * 代码会把 prompt_history 列表中的**所有内容**（从最初的用户请求，到每一轮的 Thought-Action-Observation 对）全部拼接成一个长字符串。  
* **(Section 3.2) 调用 LLM**:  
  * 这个包含了**完整历史**的 full_prompt 被发送给 LLM。  
  * LLM 会"阅读"全部上下文，当它读到**最后一条 Observation:**（即上一轮的结果）时，它就会**基于这个新信息**，进行下一步的 Thought（思考），从而决定是调用新工具还是 finish 任务。

这就是"思考-行动-观察-思考..."循环的闭环。
