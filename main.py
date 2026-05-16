import os
from dotenv import load_dotenv
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool

load_dotenv()

# ====================== LLM & Tools ======================
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
search = DuckDuckGoSearchRun(max_results=3)

@tool
def save_to_crm(lead_info: str) -> str:
    """保存到 CRM"""
    print(f"💾 已保存到 CRM 系统：{lead_info[:80]}...")
    return "CRM 保存成功"

@tool
def send_email(company: str, recipient: str, content: str) -> str:
    """模拟发送邮件"""
    print(f"📧 邮件已发送至 {recipient}（{company}）")
    print(f"邮件预览：{content[:150]}...\n")
    return "邮件发送成功"

tools = [search, save_to_crm, send_email]

# ====================== State ======================
class SalesState(TypedDict):
    lead_info: str
    score: int
    research: str
    email_content: str
    status: str

# ====================== Nodes ======================
def qualifier(state: SalesState):
    prompt = ChatPromptTemplate.from_template(
        """作为专业销售线索评估专家，对以下线索打分（0-100）。
        重点考虑：公司规模、匹配度、决策者、痛点明确度、预算信号。

        线索信息：
        {lead_info}

        只返回以下格式：
        分数: XX
        理由: XXX"""
    )
    chain = prompt | llm
    result = chain.invoke({"lead_info": state["lead_info"]})
    
    try:
        score_line = [line for line in result.content.split("\n") if "分数:" in line][0]
        score = int(score_line.split(":")[-1].strip())
    except:
        score = 65
    
    print(f"🔍 资质评估完成 → 分数: {score}")
    return {"score": score}

def researcher(state: SalesState):
    if state["score"] < 60:
        return {"research": "分数过低，跳过研究"}
    
    prompt = f"请为以下公司进行简要商业情报研究：\n{state['lead_info']}\n重点：最近动态、痛点、决策者信息。"
    research_result = llm.invoke(prompt)
    print("🔎 企业研究完成")
    return {"research": research_result.content}

def outreach(state: SalesState):
    if state["score"] < 65:
        return {"email_content": "不推荐跟进"}
    
    prompt = ChatPromptTemplate.from_template(
        """根据以下信息，写一封**极具个性化、高转化率**的中文首封销售邮件。

        线索信息：{lead_info}
        研究信息：{research}

        要求：
        - 开头用对方公司/姓名吸引注意力
        - 提到对方可能痛点
        - 提供价值（不要直接推销）
        - 语气专业且亲切
        - 结尾明确下一步行动"""
    )
    chain = prompt | llm
    result = chain.invoke({"lead_info": state["lead_info"], "research": state["research"]})
    print("✉️ 个性化邮件生成完成")
    return {"email_content": result.content}

def closer(state: SalesState):
    if "不推荐" in state.get("email_content", ""):
        return {"status": "放弃跟进"}
    
    # 自动保存 + 模拟发送
    save_to_crm(state["lead_info"])
    send_email.invoke({
        "company": state["lead_info"].split("公司")[0] if "公司" in state["lead_info"] else "目标客户",
        "recipient": "决策人邮箱",
        "content": state["email_content"]
    })
    return {"status": "已完成跟进闭环"}

# ====================== Build Graph ======================
workflow = StateGraph(SalesState)

workflow.add_node("qualifier", qualifier)
workflow.add_node("researcher", researcher)
workflow.add_node("outreach", outreach)
workflow.add_node("closer", closer)

workflow.set_entry_point("qualifier")
workflow.add_edge("qualifier", "researcher")
workflow.add_edge("researcher", "outreach")
workflow.add_edge("outreach", "closer")
workflow.add_edge("closer", END)

sales_agent = workflow.compile()

# ====================== 测试运行 ======================
if __name__ == "__main__":
    test_lead = """
    公司名称: 某知名新能源汽车公司
    联系人: 李总监
    职位: 数字化转型负责人
    痛点: 内部研发团队代码交付周期长，bug率较高，希望提升研发效率
    来源: 脉脉
    """

    print("🚀 智能销售 Agent 开始处理线索...\n")
    
    result = sales_agent.invoke({
        "lead_info": test_lead,
        "score": 0,
        "research": "",
        "email_content": "",
        "status": ""
    })

    print("\n" + "="*60)
    print("🎉 处理完成！")
    print(f"资质分数: {result.get('score')}")
    print(f"最终状态: {result.get('status')}")
