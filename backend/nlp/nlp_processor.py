import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

from config import config

try:
    import jieba
    import jieba.posseg as pseg
except ImportError:
    raise ImportError("请先安装 jieba: pip install jieba")


class NLPProcessor:
    def __init__(
        self,
        jieba_dict_path: Optional[str] = None,
        stop_words_path: Optional[str] = None,
    ):
        self.jieba_dict_path = jieba_dict_path or config.nlp.jieba_dict_path
        self.stop_words_path = stop_words_path or config.nlp.stop_words_path
        self.stop_words = set()

        self._initialize()
        self._load_stop_words()

    def _initialize(self):
        if self.jieba_dict_path and Path(self.jieba_dict_path).exists():
            jieba.load_userdict(self.jieba_dict_path)

        herb_dictionary = [
            "当归", "黄芪", "人参", "甘草", "白芍", "白术", "茯苓", "熟地黄",
            "川芎", "阿胶", "枸杞子", "菊花", "金银花", "薄荷", "陈皮", "半夏",
            "生姜", "大枣", "桂枝", "麻黄", "杏仁", "石膏", "知母", "黄柏",
            "黄连", "黄芩", "大黄", "芒硝", "枳实", "厚朴", "木香", "砂仁",
            "苍术", "藿香", "佩兰", "茯苓", "猪苓", "泽泻", "车前子", "滑石",
            "茵陈", "金钱草", "海金沙", "石韦", "瞿麦", "萹蓄", "地肤子",
            "附子", "干姜", "肉桂", "吴茱萸", "小茴香", "丁香", "高良姜",
            "陈皮", "青皮", "枳实", "木香", "香附", "乌药", "沉香", "川楝子",
            "山楂", "神曲", "麦芽", "谷芽", "莱菔子", "鸡内金",
            "使君子", "苦楝皮", "槟榔", "南瓜子",
            "大蓟", "小蓟", "地榆", "槐花", "侧柏叶", "白茅根", "三七",
            "蒲黄", "白及", "仙鹤草", "艾叶",
            "川芎", "延胡索", "郁金", "姜黄", "乳香", "没药", "丹参",
            "红花", "桃仁", "益母草", "牛膝", "鸡血藤", "王不留行",
            "半夏", "天南星", "白附子", "白芥子", "旋覆花", "桔梗",
            "川贝母", "浙贝母", "瓜蒌", "竹茹", "前胡", "苦杏仁", "紫苏子",
            "百部", "紫菀", "款冬花", "马兜铃", "枇杷叶", "桑白皮",
            "朱砂", "磁石", "龙骨", "酸枣仁", "柏子仁", "远志", "合欢皮",
            "石决明", "牡蛎", "代赭石", "羚羊角", "牛黄", "钩藤", "天麻",
            "地龙", "全蝎", "蜈蚣", "僵蚕",
            "麝香", "冰片", "苏合香", "石菖蒲",
            "人参", "西洋参", "党参", "太子参", "黄芪", "白术", "山药",
            "白扁豆", "甘草", "大枣", "蜂蜜",
            "鹿茸", "巴戟天", "淫羊藿", "仙茅", "补骨脂", "益智仁",
            "肉苁蓉", "锁阳", "菟丝子", "沙苑子", "杜仲", "续断", "蛤蚧",
            "冬虫夏草",
            "当归", "熟地黄", "白芍", "何首乌", "阿胶", "龙眼肉",
            "北沙参", "南沙参", "麦冬", "天冬", "石斛", "玉竹", "黄精",
            "枸杞子", "墨旱莲", "女贞子", "桑椹", "龟甲", "鳖甲",
            "麻黄", "桂枝", "紫苏", "生姜", "香薷", "荆芥", "防风", "羌活",
            "白芷", "细辛", "藁本", "苍耳子", "辛夷", "葱白", "胡荽",
            "薄荷", "牛蒡子", "蝉蜕", "桑叶", "菊花", "蔓荆子", "柴胡",
            "升麻", "葛根", "淡豆豉", "浮萍", "木贼",
            "石膏", "知母", "芦根", "天花粉", "竹叶", "淡竹叶", "栀子",
            "夏枯草", "决明子", "密蒙花", "青葙子",
            "黄芩", "黄连", "黄柏", "龙胆", "秦皮", "苦参", "白鲜皮",
            "金银花", "连翘", "穿心莲", "大青叶", "板蓝根", "青黛",
            "贯众", "蒲公英", "紫花地丁", "野菊花", "重楼", "拳参",
            "土茯苓", "鱼腥草", "金荞麦", "败酱草", "射干", "山豆根",
            "马勃", "青果", "锦灯笼", "金果榄", "木蝴蝶", "白头翁",
            "马齿苋", "鸦胆子", "地锦草", "委陵菜", "翻白草", "半边莲",
            "白花蛇舌草", "山慈菇", "熊胆粉", "漏芦", "白蔹", "四季青",
            "绿豆",
            "生地黄", "玄参", "牡丹皮", "赤芍", "紫草", "水牛角",
            "青蒿", "白薇", "地骨皮", "银柴胡", "胡黄连",
        ]

        for word in herb_dictionary:
            jieba.add_word(word, tag='n')

    def _load_stop_words(self):
        default_stop_words = {
            "的", "了", "是", "在", "我", "有", "和", "就",
            "不", "人", "都", "一", "一个", "上", "也", "很",
            "到", "说", "要", "去", "你", "会", "着", "没有",
            "看", "好", "自己", "这", "那", "他", "她", "它",
            "们", "什么", "怎么", "为什么", "哪", "谁", "多少",
            "几", "啊", "吧", "呢", "吗", "呀", "哦", "嗯",
            "能", "可以", "会", "应该", "必须", "要", "需要",
            "请问", "请问一下", "能不能", "可不可以", "是否",
            "有什么", "是什么", "有哪些", "哪些是", "什么是",
            "怎么样", "如何", "怎样", "用来", "用于", "可以",
            "治疗", "主治", "功效", "作用", "功能", "性味",
            "归经", "禁忌", "注意", "用法", "用量", "剂量",
            "怎么", "什么", "哪些", "哪", "吗", "呢", "啊", "吧",
        }
        self.stop_words = default_stop_words

        if self.stop_words_path and Path(self.stop_words_path).exists():
            with open(self.stop_words_path, 'r', encoding='utf-8') as f:
                for line in f:
                    word = line.strip()
                    if word:
                        self.stop_words.add(word)

    def tokenize(self, text: str, with_pos: bool = False) -> List[Tuple[str, str]]:
        if with_pos:
            words = pseg.cut(text)
            return [(word.word, word.flag) for word in words]
        else:
            return list(jieba.cut(text))

    def tokenize_without_stopwords(self, text: str) -> List[str]:
        words = self.tokenize(text)
        return [word for word in words if word not in self.stop_words and word.strip()]

    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        entities = {
            'herbs': [],
            'diseases': [],
            'symptoms': [],
            'meridians': [],
            'tastes': [],
        }

        words_with_pos = self.tokenize(text, with_pos=True)

        herb_keywords = {
            "当归", "黄芪", "人参", "甘草", "白芍", "白术", "茯苓", "熟地黄",
            "川芎", "阿胶", "枸杞子", "菊花", "金银花", "薄荷", "陈皮", "半夏",
            "桂枝", "麻黄", "大黄", "黄连", "黄芩", "黄柏", "生姜", "大枣",
            "杏仁", "石膏", "知母", "厚朴", "枳实", "木香", "砂仁", "苍术",
            "藿香", "佩兰", "泽泻", "车前子", "茵陈", "金钱草", "附子", "干姜",
            "肉桂", "吴茱萸", "香附", "乌药", "沉香", "山楂", "神曲", "麦芽",
            "丹参", "红花", "桃仁", "益母草", "牛膝", "桔梗", "川贝母", "酸枣仁",
            "天麻", "地龙", "全蝎", "蜈蚣", "鹿茸", "淫羊藿", "补骨脂", "杜仲",
            "何首乌", "麦冬", "天冬", "石斛", "玉竹", "龟甲", "鳖甲", "柴胡",
        }

        meridian_keywords = {
            "肝经", "心经", "脾经", "肺经", "肾经", "胃经", "胆经", "膀胱经",
            "三焦经", "大肠经", "小肠经", "心包经", "肝", "心", "脾", "肺", "肾",
            "胃", "胆", "膀胱", "三焦", "大肠", "小肠", "心包",
        }

        taste_keywords = {
            "辛", "甘", "酸", "苦", "咸", "涩", "淡",
            "寒", "热", "温", "凉", "平",
        }

        disease_keywords = {
            "感冒", "咳嗽", "哮喘", "支气管炎", "肺炎", "肺结核",
            "高血压", "低血压", "冠心病", "心绞痛", "心肌梗死", "心律失常",
            "胃炎", "胃溃疡", "消化不良", "便秘", "腹泻", "肠炎",
            "糖尿病", "甲亢", "甲减",
            "月经不调", "痛经", "闭经", "不孕", "更年期",
            "失眠", "头痛", "眩晕", "中风", "癫痫",
            "关节炎", "痛风", "骨质疏松",
            "湿疹", "痤疮", "脱发",
            "血虚", "气虚", "阴虚", "阳虚", "气血两虚",
            "肾虚", "脾虚", "肺虚", "心虚", "肝虚",
            "上火", "湿热", "痰湿", "血瘀",
        }

        symptom_keywords = {
            "发热", "恶寒", "出汗", "头痛", "头晕", "眩晕",
            "咳嗽", "咳痰", "气喘", "呼吸困难",
            "心悸", "胸闷", "胸痛",
            "腹痛", "腹胀", "恶心", "呕吐", "食欲不振",
            "便秘", "腹泻",
            "失眠", "多梦", "健忘",
            "乏力", "疲劳", "虚弱",
            "疼痛", "麻木", "瘙痒",
            "口干", "口苦", "口臭",
            "目赤", "目涩", "耳鸣",
        }

        for word, pos in words_with_pos:
            if word in herb_keywords:
                entities['herbs'].append(word)
            elif word in meridian_keywords:
                entities['meridians'].append(word)
            elif word in taste_keywords:
                entities['tastes'].append(word)
            elif word in disease_keywords:
                entities['diseases'].append(word)
            elif word in symptom_keywords:
                entities['symptoms'].append(word)

        for key in entities:
            entities[key] = list(dict.fromkeys(entities[key]))

        return entities

    def extract_keywords(self, text: str, top_k: int = 10) -> List[str]:
        words = self.tokenize_without_stopwords(text)

        word_freq = {}
        for word in words:
            if len(word) >= 2:
                word_freq[word] = word_freq.get(word, 0) + 1

        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:top_k]]

    def preprocess_question(self, text: str) -> Dict[str, Any]:
        text = text.strip()
        text = re.sub(r'[^\w\s]', '', text)

        tokens = self.tokenize(text, with_pos=True)
        tokens_without_stop = self.tokenize_without_stopwords(text)
        entities = self.extract_entities(text)
        keywords = self.extract_keywords(text)

        return {
            'original_text': text,
            'tokens': tokens,
            'tokens_without_stop': tokens_without_stop,
            'entities': entities,
            'keywords': keywords,
        }
