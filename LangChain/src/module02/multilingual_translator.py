'''
# ============================================================
# 作业：多语言翻译 Prompt
# 目标：多语言互译 + Few-shot 示例增强 + 流式输出的翻译工具
# ============================================================
#
# 一、依赖配置
#   1. 安装 langchain / langchain-core / python-dotenv
#   2. .env 里配置 API_KEY / BASE_URL
#   3. 用 load_dotenv() 读取配置
#
# 二、初始化聊天模型
#   1. 用 init_chat_model 创建模型实例
#   2. 传参数：model_name、model_provider、api_key、base_url、temperature
#
# 三、设计语言支持体系
#   1. SUPPORTED_LANGUAGES 字典统一管理语言：zh 中文 / en 英文 / ja 日语 /
#      ko 韩语 / fr 法语 / de 德语
#   2. 翻译前做参数校验：是否支持源语言、是否支持目标语言（避免非法输入）
#
# 四、构建 Few-shot 示例机制
#   1. EXAMPLES 结构：{(源语言, 目标语言): [{"source": ..., "target": ...}, ...]}
#   2. _get_examples(source_lang, target_lang) 动态获取示例，查不到返回 []
#
# 五、设计 Prompt 模板
#   1. 用 ChatPromptTemplate 统一管理提示词结构
#   2. System Prompt：明确模型角色 + 翻译规则
#   3. 拼接 Few-shot 示例（human 输入 / ai 输出 成对出现）
#   4. 生成 Prompt
#
# 六、实现普通翻译功能
#   1. 接收用户输入 → 2. 构建 Prompt → 3. 调用模型 → 4. 返回翻译结果
#
# 七、实现流式翻译
#   1. 使用 stream 接口
#   2. 逐块输出
#
# ============================================================

'''


from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
import os

from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

DS_AK = os.getenv('DEEPSEEK_API_KEY')
DS_BU = os.getenv('DEEPSEEK_BASE_URL')

class MultilingualTranslator:
    SUPPORTED_LANGUAGES = {
        'zh' : '中文',
        'en' : '英文',
        'ja' : '日语',
        'ko' : '韩语',
        'fr' : '法语',
        'de' : '德语'
    }
    examples = {
        ('en', 'zh') : [{'source':'Hello', 'target':'你好'}, {'source':'Thank you', 'target':'谢谢'}, {'source':'Goodbye', 'target':'再见'}],
        ('zh', 'en') : [{'source':'你好', 'target':'Hello'}, {'source':'谢谢', 'target':'Thank you'}, {'source':'再见', 'target':'Goodbye'}],
        ('en', 'ja') : [{'source':'hello', 'target':'こんにちは'}, {'source':'Thank you', 'target':'ありがとう'}, {'source':'Goodbye', 'target':'さようなら'}],
    }

    def __init__(
            self,
            model_name : str = 'deepseek-chat',
            api_key : str = None,
            base_url : str = None,
            model_provider = 'openai'
    ):
        self._api_key = api_key or DS_AK
        self._base_url = base_url or DS_BU

        self.model = init_chat_model(
            model=model_name,
            model_provider=model_provider,
            api_key=self._api_key,
            base_url=self._base_url,
            temperature=0.7
        )

    def _get_examples(self, source_lang: str, target_lang: str):
        key = (source_lang, target_lang)
        return self.examples.get(key, [])


    def _create_prompt(self, source_lang: str, target_lang: str):

        if source_lang not in self.SUPPORTED_LANGUAGES:
            raise ValueError(f'不支持的源语言：{source_lang}')
        if target_lang not in self.SUPPORTED_LANGUAGES:
            raise ValueError(f'不支持的目标语言：{target_lang}')

        source_name = self.SUPPORTED_LANGUAGES[source_lang]
        target_name = self.SUPPORTED_LANGUAGES[target_lang]

        system_messages = f'你是一位翻译专家，把{source_name}翻译成{target_name}。规则：1、准确；2、保持语气；3、地道表达'

        messages = [
            ('system', system_messages),
        ]

        examples = self._get_examples(source_lang, target_lang)

        for ex in examples:
            messages.append(('human', ex['source']))
            messages.append(('ai', ex['target']))

        messages.append(('human', '{text}'))

        return ChatPromptTemplate.from_messages(messages)

    def translate(self, text: str, source_lang: str, target_lang: str):
        prompt = self._create_prompt(source_lang, target_lang)
        messages = prompt.format_messages(text=text)
        response = self.model.invoke(messages)
        return response.content

    def translate_stream(self, text: str, source_lang: str, target_lang: str):
        prompt = self._create_prompt(source_lang, target_lang)
        messages = prompt.format_messages(text=text)
        response = self.model.stream(messages)

        for chunk in response:
            if chunk.content == '':
                continue
            yield chunk.content

if __name__ == '__main__':
    MT = MultilingualTranslator()

    result = MT.translate(
        'Artificial intelligence is transforming the world.',
        source_lang='en',
        target_lang='zh'
    )
    print(f'翻译结果：{result}')

    print('流式翻译：', end='')
    for chunk in MT.translate_stream(
        "机器学习是人工智能的一个重要分支。",
        source_lang='zh',
        target_lang='en'
    ):
        print(chunk, end='', flush=True)
    print()

