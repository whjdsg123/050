from typing import Dict, Any, List
from loguru import logger

from .graph_builder import GraphBuilder
from .graph_query import GraphQuery


EXAMPLE_HERBS: List[Dict[str, Any]] = [
    {
        'name': '当归',
        'pinyin': 'Danggui',
        'latin_name': 'Angelicae Sinensis Radix',
        'alias': '干归、秦归、云归、西当归、岷当归',
        'source': '伞形科植物当归的干燥根',
        'habitat': '主产于甘肃、云南、四川等地',
        'collection': '秋末采挖，除去须根及泥沙，待水分稍蒸发后，捆成小把，上棚，用烟火慢慢熏干',
        'shape': '略呈圆柱形，下部有支根3～5条或更多，长15～25cm。表面黄棕色至棕褐色，具纵皱纹及横长皮孔样突起',
        'taste': '甘、辛',
        'nature': '温',
        'meridian': '归肝、心、脾经',
        'functions': '补血活血，调经止痛，润肠通便',
        'indications': '血虚萎黄，眩晕心悸，月经不调，经闭痛经，虚寒腹痛，风湿痹痛，跌扑损伤，痈疽疮疡，肠燥便秘',
        'usage_dosage': '6～12g',
        'contraindications': '湿盛中满、大便泄泻者忌服',
        'chemical_components': '含挥发油、阿魏酸、烟酸、琥珀酸等',
        'pharmacological_actions': '具有抗心律失常、抗血栓、改善微循环、增强免疫功能等作用',
        'clinical_application': '用于治疗冠心病、血栓闭塞性脉管炎、痛经等',
    },
    {
        'name': '黄芪',
        'pinyin': 'Huangqi',
        'latin_name': 'Astragali Radix',
        'alias': '黄耆、绵芪、绵黄芪',
        'source': '豆科植物蒙古黄芪或膜荚黄芪的干燥根',
        'habitat': '主产于内蒙古、山西、黑龙江等地',
        'collection': '春、秋二季采挖，除去须根及根头，晒干',
        'shape': '呈圆柱形，有的有分枝，上端较粗，长30～90cm，直径1～3.5cm。表面淡棕黄色或淡棕褐色，有不整齐的纵皱纹或纵沟',
        'taste': '甘',
        'nature': '微温',
        'meridian': '归肺、脾经',
        'functions': '补气升阳，固表止汗，利水消肿，生津养血，行滞通痹，托毒排脓，敛疮生肌',
        'indications': '气虚乏力，食少便溏，中气下陷，久泻脱肛，便血崩漏，表虚自汗，气虚水肿，内热消渴，血虚萎黄，半身不遂，痹痛麻木，痈疽难溃，久溃不敛',
        'usage_dosage': '9～30g',
        'contraindications': '凡表实邪盛、内有积滞、阴虚阳亢、疮疡初起或溃后热毒尚盛等证，均不宜用',
        'chemical_components': '含黄芪甲苷、黄酮类、氨基酸、多糖等',
        'pharmacological_actions': '具有增强免疫功能、抗衰老、抗应激、降压、保肝等作用',
        'clinical_application': '用于治疗冠心病、慢性肾炎、糖尿病等',
    },
    {
        'name': '人参',
        'pinyin': 'Renshen',
        'latin_name': 'Ginseng Radix et Rhizoma',
        'alias': '人衔、鬼盖、黄参、玉精、血参、土精、地精、金井玉阑、孩儿参、棒槌',
        'source': '五加科植物人参的干燥根和根茎',
        'habitat': '主产于吉林、辽宁、黑龙江等地',
        'collection': '多于秋季采挖，洗净经晒干或烘干',
        'shape': '主根呈纺锤形或圆柱形，长3～15cm，直径1～2cm。表面灰黄色，上部或全体有疏浅断续的粗横纹及明显的纵皱，下部有支根2～3条，并着生多数细长的须根',
        'taste': '甘、微苦',
        'nature': '微温',
        'meridian': '归脾、肺、心、肾经',
        'functions': '大补元气，复脉固脱，补脾益肺，生津养血，安神益智',
        'indications': '体虚欲脱，肢冷脉微，脾虚食少，肺虚喘咳，津伤口渴，内热消渴，气血亏虚，久病虚羸，惊悸失眠，阳痿宫冷',
        'usage_dosage': '3～9g，另煎兑服；也可研粉吞服，一次2g，一日2次',
        'contraindications': '不宜与藜芦、五灵脂同用。实证、热证而正气不虚者忌服',
        'chemical_components': '含人参皂苷、挥发油、多糖、氨基酸等',
        'pharmacological_actions': '具有调节中枢神经系统、改善心血管功能、增强免疫功能、抗衰老等作用',
        'clinical_application': '用于治疗休克、冠心病、糖尿病、神经衰弱等',
    },
    {
        'name': '甘草',
        'pinyin': 'Gancao',
        'latin_name': 'Glycyrrhizae Radix et Rhizoma',
        'alias': '国老、甜草、甜根子、乌拉尔甘草',
        'source': '豆科植物甘草、胀果甘草或光果甘草的干燥根和根茎',
        'habitat': '主产于内蒙古、甘肃、新疆等地',
        'collection': '春、秋二季采挖，除去须根，晒干',
        'shape': '甘草根呈圆柱形，长25～100cm，直径0.6～3.5cm。外皮松紧不一。表面红棕色或灰棕色，具显著的纵皱纹、沟纹、皮孔及稀疏的细根痕',
        'taste': '甘',
        'nature': '平',
        'meridian': '归心、肺、脾、胃经',
        'functions': '补脾益气，清热解毒，祛痰止咳，缓急止痛，调和诸药',
        'indications': '脾胃虚弱，倦怠乏力，心悸气短，咳嗽痰多，脘腹、四肢挛急疼痛，痈肿疮毒，缓解药物毒性、烈性',
        'usage_dosage': '2～10g',
        'contraindications': '不宜与海藻、京大戟、红大戟、甘遂、芫花同用。湿盛胀满、水肿者不宜用',
        'chemical_components': '含甘草甜素、甘草次酸、黄酮类等',
        'pharmacological_actions': '具有肾上腺皮质激素样作用、抗炎、抗过敏、抗溃疡、解毒等作用',
        'clinical_application': '用于治疗消化性溃疡、肝炎、支气管炎、食物中毒等',
    },
    {
        'name': '白芍',
        'pinyin': 'Baishao',
        'latin_name': 'Paeoniae Radix Alba',
        'alias': '白芍药、金芍药',
        'source': '毛茛科植物芍药的干燥根',
        'habitat': '主产于浙江、安徽、四川等地',
        'collection': '夏、秋二季采挖，洗净，除去头尾及细根，置沸水中煮后除去外皮或去皮后再煮，晒干',
        'shape': '呈圆柱形，平直或稍弯曲，两端平截，长5～18cm，直径1～2.5cm。表面类白色或淡棕红色，光洁或有纵皱纹及细根痕，偶有残存的棕褐色外皮',
        'taste': '苦、酸',
        'nature': '微寒',
        'meridian': '归肝、脾经',
        'functions': '养血调经，敛阴止汗，柔肝止痛，平抑肝阳',
        'indications': '血虚萎黄，月经不调，崩漏，自汗，盗汗，胁痛，腹痛，四肢挛痛，头痛眩晕',
        'usage_dosage': '6～15g',
        'contraindications': '不宜与藜芦同用。阳衰虚寒之证不宜用',
        'chemical_components': '含芍药苷、芍药内酯苷、苯甲酸等',
        'pharmacological_actions': '具有解痉、镇痛、抗惊厥、扩张血管、抗血栓等作用',
        'clinical_application': '用于治疗冠心病、高血压、肝炎、痛经等',
    },
]

EXAMPLE_DISEASES: List[Dict[str, Any]] = [
    {
        'name': '血虚',
        'alias': '血虚证',
        'description': '指血液亏虚，脏腑、经络、形体失养，以面色淡白或萎黄，唇舌爪甲色淡，头晕眼花，心悸多梦，手足发麻，妇女月经量少、色淡、后期或经闭，脉细等为常见证候',
        'symptoms': '面色淡白或萎黄，唇舌爪甲色淡，头晕眼花，心悸多梦，手足发麻，妇女月经量少、色淡',
        'causes': '失血过多，或久病阴血虚耗，或脾胃功能失常，水谷精微不能化生血液等',
    },
    {
        'name': '气虚',
        'alias': '气虚证',
        'description': '指由于元气不足引起的一系列病理变化及证候，表现为身体虚弱、面色苍白、呼吸短促、四肢乏力、头晕、动则汗出、语声低微等',
        'symptoms': '身体虚弱，面色苍白，呼吸短促，四肢乏力，头晕，动则汗出，语声低微',
        'causes': '先天禀赋不足，或后天失养，或劳伤过度而耗损，或久病不复，或肺脾肾等脏腑功能减退，气的生化不足等',
    },
    {
        'name': '月经不调',
        'alias': '月经失调',
        'description': '妇科常见病，表现为月经周期或出血量的异常，或是月经前、经期时的腹痛及全身症状',
        'symptoms': '月经周期提前或延后7天以上，或先后无定期，出血量异常，经前、经期腹痛',
        'causes': '情绪异常、寒冷刺激、节食、嗜烟酒、器质性病变等',
    },
    {
        'name': '便秘',
        'alias': '大便秘结',
        'description': '指排便频率减少，一周内大便次数少于2～3次，或者2～3天才大便1次，粪便量少且干结',
        'symptoms': '便意少，便次也少；排便艰难、费力；排便不畅；大便干结、硬便，排便不净感',
        'causes': '进食量少或食物缺乏纤维素或水分不足，工作紧张、生活节奏过快，腹肌及盆腔肌张力不足，肠道病变等',
    },
]

EXAMPLE_RECIPES: List[Dict[str, Any]] = [
    {
        'name': '当归补血汤',
        'alias': '',
        'composition': '黄芪30g，当归6g',
        'preparation': '上药哎咀，都作一服。用水300毫升，煎至150毫升，去滓，空腹时温服',
        'usage': '水煎服，空腹时温服',
        'functions': '补气生血',
        'indications': '血虚阳浮发热证。肌热面红，烦渴欲饮，脉洪大而虚，重按无力。亦治妇人经期、产后血虚发热头痛；或疮疡溃后，久不愈合者',
        'contraindications': '阴虚发热证忌用',
    },
    {
        'name': '四君子汤',
        'alias': '',
        'composition': '人参、白术、茯苓、甘草各等分',
        'preparation': '上为细末。每服二钱，水一盏，煎至七分，通口服，不拘时；入盐少许，白汤点亦得',
        'usage': '水煎服',
        'functions': '益气健脾',
        'indications': '脾胃气虚证。面色萎白，语声低微，气短乏力，食少便溏，舌淡苔白，脉虚弱',
        'contraindications': '实证或热证忌用',
    },
    {
        'name': '四物汤',
        'alias': '',
        'composition': '当归、川芎、白芍、熟地黄各等分',
        'preparation': '上为粗末。每服三钱，水一盏半，煎至八分，去渣，空心食前热服',
        'usage': '水煎服，空腹或饭前服',
        'functions': '补血调血',
        'indications': '营血虚滞证。头晕目眩，心悸失眠，面色无华，妇人月经不调，量少或经闭不行，脐腹作痛，舌淡，脉细弦或细涩',
        'contraindications': '阴虚发热，血崩气脱之证忌用',
    },
]

EXAMPLE_RELATIONSHIPS = {
    'treats': [
        ('当归', '血虚'),
        ('当归', '月经不调'),
        ('当归', '便秘'),
        ('黄芪', '气虚'),
        ('人参', '气虚'),
        ('人参', '血虚'),
        ('甘草', '气虚'),
        ('白芍', '血虚'),
        ('白芍', '月经不调'),
    ],
    'contains': [
        ('当归补血汤', '当归', {'dosage': '6g'}),
        ('当归补血汤', '黄芪', {'dosage': '30g'}),
        ('四君子汤', '人参', {'dosage': '等分'}),
        ('四君子汤', '白术', {'dosage': '等分'}),
        ('四君子汤', '茯苓', {'dosage': '等分'}),
        ('四君子汤', '甘草', {'dosage': '等分'}),
        ('四物汤', '当归', {'dosage': '等分'}),
        ('四物汤', '白芍', {'dosage': '等分'}),
    ],
    'incompatible': [
        ('甘草', '海藻', {'description': '十八反：甘草反海藻、大戟、甘遂、芫花'}),
        ('甘草', '京大戟', {'description': '十八反：甘草反大戟'}),
        ('甘草', '甘遂', {'description': '十八反：甘草反甘遂'}),
        ('甘草', '芫花', {'description': '十八反：甘草反芫花'}),
        ('人参', '藜芦', {'description': '十八反：诸参辛芍叛藜芦'}),
        ('白芍', '藜芦', {'description': '十八反：诸参辛芍叛藜芦'}),
        ('人参', '五灵脂', {'description': '十九畏：人参畏五灵脂'}),
    ],
}


def create_example_data(builder: GraphBuilder = None) -> Dict[str, int]:
    if builder is None:
        builder = GraphBuilder()

    logger.info("开始创建示例数据...")

    builder.create_constraints()

    herb_count = builder.batch_create_herbs(EXAMPLE_HERBS)
    disease_count = builder.batch_create_diseases(EXAMPLE_DISEASES)
    recipe_count = builder.batch_create_recipes(EXAMPLE_RECIPES)

    treats_count = 0
    for herb_name, disease_name in EXAMPLE_RELATIONSHIPS['treats']:
        builder.create_treats_relationship(herb_name, disease_name, {'source': 'example'})
        treats_count += 1

    contains_count = 0
    for recipe_name, herb_name, props in EXAMPLE_RELATIONSHIPS['contains']:
        builder.create_contains_relationship(recipe_name, herb_name, {'source': 'example', **props})
        contains_count += 1

    incompatible_count = 0
    for herb1, herb2, props in EXAMPLE_RELATIONSHIPS['incompatible']:
        builder.create_incompatible_relationship(herb1, herb2, {'source': 'example', **props})
        incompatible_count += 1

    stats = builder.get_graph_stats()

    logger.info("=" * 60)
    logger.info("示例数据创建完成!")
    logger.info(f"药材节点: {herb_count}")
    logger.info(f"病症节点: {disease_count}")
    logger.info(f"方剂节点: {recipe_count}")
    logger.info(f"TREATS关系: {treats_count}")
    logger.info(f"CONTAINS关系: {contains_count}")
    logger.info(f"INCOMPATIBLE关系: {incompatible_count}")
    logger.info("=" * 60)

    return {
        'herbs': herb_count,
        'diseases': disease_count,
        'recipes': recipe_count,
        'treats_relationships': treats_count,
        'contains_relationships': contains_count,
        'incompatible_relationships': incompatible_count,
    }
