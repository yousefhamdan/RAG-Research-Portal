import json
from abc import abstractmethod
from datetime import datetime
from threading import Lock
from typing import Annotated, Any, Literal, Optional, TypedDict, Union
from uuid import uuid4

from bson.objectid import ObjectId
from IPython.display import Image, display
from langchain.prompts import ChatPromptTemplate
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import tools_condition

from ai_ops.tools import web_search_tool
from config import OPENAI_API_KEY, OPENAI_API_MODEL
from utils.logger import log_response


class ToolsState(TypedDict):
    messages: Annotated[list, add_messages]


class GenericState(TypedDict):
    messages: Annotated[list, add_messages]


class CustomToolNode:
    def __init__(self, tools: list):
        self.tools = {tool.name: tool for tool in tools}

    async def __call__(self, inputs: dict[str, list]):
        outputs = []
        messages = inputs.get("messages", [])
        message = messages[-1]

        for tool_call in message.tool_calls:
            tool_message = {"tool_name": tool_call["name"], "messages": messages}
            tool_result = await self.tools[tool_call["name"]].ainvoke({"arg": tool_message})
            outputs.append(
                ToolMessage(content=json.dumps(tool_result, ensure_ascii=False), name=tool_call["name"], tool_call_id=tool_call["id"])
            )
        return {"messages": outputs}


class Chain:
    GRAPH_IMG_PATH = "chatbot/graph_images/GraphImg.png"
    CONVO_SIZE_THRESHOLD = 3

    def __init__(self, news_id: Optional[ObjectId] = None, user_id: Optional[ObjectId] = None):
        self._news_id = str(news_id)
        self._user_id = str(user_id)

        self.lock = Lock()
        self.thread_id = str(uuid4())
        self.config = {"configurable": {"thread_id": self.thread_id}}

        self.llm = self.init_model()
        self.memory = MemorySaver()
        self.graph = self.initialize_graph()
        self.convo_limiter = ConversationLimiter(self)

    @property
    def news_id(self) -> str:
        return self._news_id

    @news_id.setter
    def news_id(self, id: str):
        self._news_id = id

    @property
    def user_id(self) -> str:
        return self._user_id

    @user_id.setter
    def user_id(self, id: str):
        self._user_id = id

    @classmethod
    @abstractmethod
    def init_model(cls) -> Any:
        pass

    @abstractmethod
    async def chatbot(self, state: ToolsState | GenericState) -> dict:
        pass


    def get_state(self) -> dict[str, list]:
        return self.graph.get_state(self.config).values  # type: ignore

    def set_state(self, messages: Union[dict[str, list], list], append: bool = False):
        if not append:
            self.memory = MemorySaver()
            self.graph = self.initialize_graph()
        if isinstance(messages, list):
            messages = {"messages": messages}
        elif not isinstance(messages, dict):
            raise TypeError("<Error: 'messages' parameter should either be a list or a dictionary of list>")
        self.graph.update_state(self.config, messages)  # type: ignore


    def log_result(self, response: dict):
        system_message = [message.content for message in response if isinstance(message, SystemMessage)][-1]
        human_message = [message.content for message in response if isinstance(message, HumanMessage)][-1]
        ai_message = [message.content for message in response if isinstance(message, AIMessage)][-1]

        log_response(self.news_id, system_message, human_message, ai_message, self.user_id, self.thread_id)  # type: ignore

    async def send_prompt(self, prompt: list, log: bool = True) -> str:
        if log and not self.user_id:
            raise ValueError("<Error: cannot use logger when user_id is not provided>")

        with self.lock:
            response = await self.graph.ainvoke({"messages": prompt}, config=self.config)  # type: ignore
            response = response["messages"]
            if log:
                self.log_result(response)

            self.convo_limiter.run()
            ai_response = [message.content for message in response if isinstance(message, AIMessage)][-1]
            return ai_response  # type: ignore


# TODO: Requires minimal refactoring.
class ConversationLimiter:
    CONVO_SIZE_THRESHOLD = 3

    def __init__(self, chain_obj: Chain):
        self.chain = chain_obj

    def trim_conversations(self, conversations, threshold):
        first_convo = conversations[0]
        last_convo = conversations[-1]
        middle_convos = conversations[1:-1]

        if len(middle_convos) > threshold:
            middle_convos.pop(0)

        return first_convo + self.flatten_list(middle_convos) + last_convo

    def flatten_list(self, list):
        flattened_list = []
        for convo in list:
            flattened_list.extend(convo)
        return flattened_list

    def group_conversations(self, messages):
        system_indices = [index for index, message in enumerate(messages) if isinstance(message, SystemMessage)]

        if len(system_indices) < 2:
            return [messages]

        conversations = []
        for idx in range(len(system_indices)):
            start_index = system_indices[idx]
            end_index = system_indices[idx + 1] if idx + 1 < len(system_indices) else len(messages)
            conversations.append(messages[start_index:end_index])

        return conversations

    def run(self):
        messages = self.chain.get_state().get("messages", [])
        conversations = self.group_conversations(messages)

        if len(conversations) <= self.CONVO_SIZE_THRESHOLD + 2:
            trimmed_messages = self.flatten_list(conversations)
        else:
            trimmed_messages = self.trim_conversations(conversations, self.CONVO_SIZE_THRESHOLD)

        self.chain.set_state(trimmed_messages)


class ToolsChain(Chain):
    TOOLS = [web_search_tool]

    @classmethod
    def init_model(cls) -> Any:
        llm = ChatOpenAI(model=OPENAI_API_MODEL, api_key=OPENAI_API_KEY)  # type: ignore
        llm = llm.bind_tools(cls.TOOLS)
        return llm

    async def chatbot(self, state: ToolsState) -> dict:
        messages = state.get("messages", [])
        print(f"\n\nChatbot input:\n{messages}")

        response = await self.llm.ainvoke(messages)
        print(f"\n\nChatbot output:\n{response}")

        messages.append(response)
        return {"messages": messages}



class GenericChain(Chain):
    @classmethod
    def init_model(cls) -> Any:
        llm = ChatOpenAI(model=OPENAI_API_MODEL, api_key=OPENAI_API_KEY, temperature=1.0)  # type: ignore
        return llm

    async def chatbot(self, state: GenericState) -> dict:
        messages = state.get("messages", [])
        print(f"\n\nChatbot input:\n{messages}")

        response = await self.llm.ainvoke(messages)
        print(f"\n\nChatbot output:\n{response}")

        messages.append(response)
        return {"messages": messages}



class BasicChain(Chain):
    @classmethod
    def init_model(cls) -> Any:
        llm = ChatOpenAI(model=OPENAI_API_MODEL, api_key=OPENAI_API_KEY)  # type: ignore
        return llm

    # TODO: Requires refactoring.
    async def send_prompt(self, prompt: list, log: bool = True, parser: Literal["str", "json"] = "str", invoke_vars: dict = {}):
        prompt = ChatPromptTemplate.from_messages(prompt)  # type: ignore
        if parser == "str":
            output_parser = StrOutputParser()
        elif parser == "json":
            output_parser = JsonOutputParser()
        else:
            raise ValueError("<Error: invalid value for 'parser' parameter>\nPossible values: ['str', 'json']")

        chain: Runnable = prompt | self.llm | output_parser
        result = await chain.ainvoke(invoke_vars)
        if log:
            system_message = next((m.content for m in prompt.messages if isinstance(m, SystemMessage)), "")
            human_message = next((m.content for m in prompt.messages if isinstance(m, HumanMessage)), "")
            ai_message = result if isinstance(result, str) else str(result)
            log_response(
                news_id=self.news_id,
                system_message=system_message,
                user_message=human_message,
                ai_response=ai_message,
                user_id=self.user_id,
                session_id=self.thread_id,
            )

        return result


if __name__ == "__main__":
    from scripts.map_prompt import research_mapper
    title = '"تولبار".. مدرعة تركية متعددة المهام برتبة "دبابة خفيفة"'
    content =""" تراهن تركيا على مدرعة "تولبار" Tulbar متعددة المهام لتعزيز قدراتها العسكرية والوصول إلى أسواق خارجية، في محاولة لتقديم مركبة "دعم" أخف وزناً من الدبابات التقليدية لدعم قوات المشاة، أو الوحدات المدرعة.
واستعرضت أنقرة مدرعتها، التي تُصنَّف كـ"دبابة خفيفة"، وتعمل كناقلة جنود مصفحة ومدرعة قتالية في الوقت ذاته، ضمن فعاليات معرض آيدكس IDEX الدولي 2025 في أبوظبي بالإمارات.
وقال هالوك بلكان، ممثل عن شركة "أوتوكار" Aotokar التركية المصنعة للمدرعة، إنها "تتميز بقدرة حركية عالية، ما يجعلها أسرع مقارنة بالدبابات القتالية العادية الدبابات القتالية الرئيسية".
وأضاف بلكان: "هذه المدرعة توفر أيضاً قوة نيران معززة حتى بالنسبة لدبابة خفيفة، ما يمنح الجنود وأفراد الطاقم مستوى أعلى من الأمان والدقة القتالية"، مشيراً إلى أنها "تتمتع بقوة وسرعة محسّنة في ساحة المعركة".
ولفت إلى أن السلاسل المجنزرة التي تسيّر المدرعة قابلة للتعديل من داخل المركبة، موضحاً: "على سبيل المثال، حال انفجار لغم أرضي، وأدى إلى فقدان إحدى السلاسل، يمكن تعديل ضغطها وشدّها داخلياً، ما يتيح إصلاحها ميدانياً حتى أثناء المعركة، وهذه من بين الميزات الرئيسية".
الحماية والتسليح
وبشأن يتعلق بأنظمة الحماية والدروع، بيَّن بلكان أن "تولبار" مضادة للألغام، والصواريخ، والمتفجرات، كما أنها" مزودة بحماية بالستية بمستويات مختلفة"، مضيفاً أن "مستويات التدريع فيها يمكن تعديلها وفقاً للحاجة في الميدان، وحسب رغبة العملاء".
وبشأن التسليح، نبَّه إلى أن المدرعة "تولبار" مزودة بمدفع رئيسي عيار 120 ملم، ومدفع رشاش مثبت عيار 12. 7 ملم، إلى جانب مدفع أوتوماتيكي إضافي، وجميعها مدمجة في برج HITFACT MkII المدفعي الذي طورته شركة "ليونارد" Leonard الإيطالية.
منظومة الدفاع الجوي التركية Gürz.. بديل محتمل لـPantsir الروسي
دخلت منظومة الدفاع الجوي الهجينة Gürz الذي طورته شركة Aselsan التركية، الإنتاج التسلسلي في عام 2024، ما يضعه بديلاً محتملاً لنظام Pantsir-S1 الروسي.
ويُعد HITFACT MkII أول برج مدفعي في العالم مزود بمدفع دبابة قتال رئيسية عالي الضغط يتم تثبيته على مركبة بعجلات 8×8، ويتميز بنظام مستشعرات بصرية إلكترونية رقمية بالكامل، وتحسينات في مستوى الحماية، بالإضافة إلى محركات كهربائية للبرج، ما يوفر أعلى مستويات الأمان والأداء القتالي.
ونوَّه بلكان إلى أن "المدرعة توفر كذلك بعض المواصفات الخاصة التي تتيح للجنود تثبيت أسلحتهم الشخصية في نقاط محددة داخل المركبة، ما يتيح لهم إمكانية الدفاع والهجوم في آنٍ واحد".
دبابة خفيفة الوزن
وذكر بلكان أن "الوزن الأقصى للمدرعة "تولبار" يصل إلى 45 طناً، لهذا تُصنّف كدبابة خفيفة، إذ أن الدبابات القتالية الرئيسية يتراوح وزنها عادة يتجاوز 60 طناً".
وبالنظر إلى الوزن الإجمالي للمدرعة، قال إنه "يمكن تجهيز تولبار بمحركات تتراوح قوتها بين 700 و1100 حصان، كما يمكن تزويدها بسلاسل مجنزرة من المطاط أو الفولاذ، وفق بيئة التشغيل والمهام القتالية التي ستُستخدم فيها".
وأشار بلكان إلى أن مدفع المدرعة "تولبار" قد يصل إلى 5 كيلومترات، ولكن لتحقيق دقة تصويب مثالية، يُفضّل أن يكون الهدف على بُعد 3. 5 كيلومتر.
وأضاف: "أنظمة الملاحة والمراقبة في المدرعة يتم التحكم به من قِبَل طاقم متخصص داخلها، حيث يدير الأنظمة القتالية والتشغيلية كافة".
وتابع: يمكن تزويد برج HITFACT MkII كذلك بآلية تلقيم ذاتي قادرة على استيعاب ما يصل إلى 12 قذيفة، ويختلف تكوين الطاقم وفقاً لخيارات التسليح، إذ يتكون الطاقم من فردين عسكريين عند استخدام نظام التلقيم الذاتي، أو 3 أفراد في حالة اختيار التلقيم اليدوي"."""
    prompt = research_mapper("fact_extraction",)
    results = ToolsChain().send_prompt(prompt=prompt, log=False)
    print(results)
