#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v30 — data-hanja.js 65자 zhWords(중국어 활용) 채우기 + 간체(simp) 자형 교정

2026-12-19 현정님 지적: 鑑 상세 시트 "이건 왜 중국어 없어?" (스크린샷 1000061080)
 · data-hanja.js 1,800자 중 65자에 zhWords: [] (한국 정자·이체자 키와 중국 표준 번체 매칭 누락)
 · 畓(한국 국자)은 중국어 단어가 없으므로 빈 목록을 유지하고 상세 시트에 안내 문구를 띄운다.
 · 한국 이체자(槪·敎·眞…)의 simp 가 중국 표준 간체로 바뀌지 않아 있던 것도 함께 교정한다.
   (예: 槪 simp 槪 → 概 · 敎 敎 → 教 · 沈 沈 → 沉, 沈 병음 shěn → chén, 査 zhā → chá)

실행: python3 work/happystudy/qa/hanja-v30/_src/apply_zhwords.py
"""
import json, pathlib

APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
SRC = APP / 'data-hanja.js'
TOKEN = 'window.HJ_HANJA='


def W(w, py, mean):
    return {'w': w, 'py': py, 'mean': mean}


# trad: (simp, pinyin(optional), [zhWords x2])
FILL = {
    '鑑': ('鉴', None, [W('鉴别', 'jiàn bié', '감별하다'), W('借鉴', 'jiè jiàn', '거울로 삼다·참고하다')]),
    '槪': ('概', None, [W('概念', 'gài niàn', '개념'), W('大概', 'dà gài', '대략')]),
    '擧': ('举', None, [W('举行', 'jǔ xíng', '거행하다'), W('选举', 'xuǎn jǔ', '선거하다')]),
    '鷄': ('鸡', None, [W('鸡蛋', 'jī dàn', '계란'), W('鸡肉', 'jī ròu', '닭고기')]),
    '啓': ('启', None, [W('启发', 'qǐ fā', '깨우치다·계발하다'), W('启动', 'qǐ dòng', '시동을 걸다·시작하다')]),
    '鑛': ('矿', None, [W('矿石', 'kuàng shí', '광석'), W('煤矿', 'méi kuàng', '탄광')]),
    '敎': ('教', None, [W('教室', 'jiào shì', '교실'), W('教育', 'jiào yù', '교육')]),
    '旣': ('既', None, [W('既然', 'jì rán', '기왕에·~이니'), W('既定', 'jì dìng', '이미 정해진')]),
    # 畓 — 한국에서 만든 국자. 중국어 활용 단어 없음(상세 시트 안내 문구로 처리)
    '郞': ('郎', None, [W('新郎', 'xīn láng', '신랑'), W('伴郎', 'bàn láng', '신랑 들러리')]),
    '鍊': ('炼', None, [W('锻炼', 'duàn liàn', '단련하다'), W('提炼', 'tí liàn', '추출·정제하다')]),
    '隷': ('隶', None, [W('奴隶', 'nú lì', '노예'), W('隶属', 'lì shǔ', '예속되다')]),
    '晩': ('晚', None, [W('晚上', 'wǎn shang', '저녁·밤'), W('晚饭', 'wǎn fàn', '저녁 식사')]),
    '倣': ('仿', None, [W('模仿', 'mó fǎng', '모방하다'), W('仿佛', 'fǎng fú', '마치 ~인 듯')]),
    '飜': ('翻', None, [W('翻译', 'fān yì', '번역하다'), W('翻身', 'fān shēn', '몸을 뒤집다·재기하다')]),
    '屛': ('屏', None, [W('屏幕', 'píng mù', '스크린'), W('屏风', 'píng fēng', '병풍')]),
    '竝': ('并', None, [W('合并', 'hé bìng', '합병하다'), W('并且', 'bìng qiě', '게다가·그리고')]),
    '峯': ('峰', None, [W('山峰', 'shān fēng', '산봉우리'), W('高峰', 'gāo fēng', '고봉·정상')]),
    '祕': ('秘', None, [W('秘密', 'mì mì', '비밀'), W('秘书', 'mì shū', '비서')]),
    '氷': ('冰', None, [W('冰箱', 'bīng xiāng', '냉장고'), W('冰淇淋', 'bīng qí lín', '아이스크림')]),
    '巳': (None, None, [W('巳时', 'sì shí', '사시(오전 9~11시)'), W('乙巳', 'yǐ sì', '을사(간지)')]),
    '査': ('查', 'chá', [W('检查', 'jiǎn chá', '검사하다'), W('调查', 'diào chá', '조사하다')]),
    '尙': ('尚', None, [W('时尚', 'shí shàng', '유행·패션'), W('高尚', 'gāo shàng', '고상한')]),
    '敍': ('叙', None, [W('叙述', 'xù shù', '서술하다'), W('叙旧', 'xù jiù', '옛이야기를 나누다')]),
    '緖': ('绪', None, [W('情绪', 'qíng xù', '감정·기분'), W('头绪', 'tóu xù', '실마리')]),
    '脣': ('唇', None, [W('嘴唇', 'zuǐ chún', '입술'), W('唇膏', 'chún gāo', '립스틱')]),
    '昇': ('升', None, [W('上升', 'shàng shēng', '상승하다'), W('升级', 'shēng jí', '승급하다·업그레이드하다')]),
    '愼': ('慎', None, [W('慎重', 'shèn zhòng', '신중하다'), W('谨慎', 'jǐn shèn', '조심성 있는')]),
    '巖': ('岩', None, [W('岩石', 'yán shí', '암석'), W('岩浆', 'yán jiāng', '마그마')]),
    '汝': (None, None, [W('汝窑', 'rǔ yáo', '여요(도자기)'), W('汝南', 'rǔ nán', '여남(지명)')]),
    '硏': ('研', None, [W('研究', 'yán jiū', '연구하다'), W('钻研', 'zuān yán', '파고들다')]),
    '汚': ('污', None, [W('污染', 'wū rǎn', '오염시키다'), W('贪污', 'tān wū', '횡령·부패')]),
    '臥': ('卧', None, [W('卧室', 'wò shì', '침실'), W('卧铺', 'wò pù', '침대칸')]),
    '慾': ('欲', None, [W('欲望', 'yù wàng', '욕망'), W('食欲', 'shí yù', '식욕')]),
    '爲': ('为', None, [W('因为', 'yīn wèi', '왜냐하면·때문에'), W('为了', 'wèi le', '~을 위해')]),
    '僞': ('伪', None, [W('伪造', 'wěi zào', '위조하다'), W('虚伪', 'xū wěi', '위선적·허위적')]),
    '遊': ('游', None, [W('旅游', 'lǚ yóu', '여행'), W('游泳', 'yóu yǒng', '수영')]),
    '酉': (None, None, [W('酉时', 'yǒu shí', '유시(오후 5~7시)'), W('乙酉', 'yǐ yǒu', '을유(간지)')]),
    '飮': ('饮', None, [W('饮料', 'yǐn liào', '음료'), W('饮食', 'yǐn shí', '음식·식사')]),
    '矣': (None, None, [W('足矣', 'zú yǐ', '그만하면 충분하다'), W('久矣', 'jiǔ yǐ', '이미 오래다')]),
    '寅': (None, None, [W('寅时', 'yín shí', '인시(새벽 3~5시)'), W('甲寅', 'jiǎ yín', '갑인(간지)')]),
    '壬': (None, None, [W('壬辰', 'rén chén', '임진(간지)'), W('壬午', 'rén wǔ', '임오(간지)')]),
    '玆': ('兹', None, [W('兹有', 'zī yǒu', '이에 ~이 있음'), W('今兹', 'jīn zī', '금년·지금')]),
    '墻': ('墙', None, [W('墙壁', 'qiáng bì', '벽'), W('围墙', 'wéi qiáng', '담장')]),
    '奬': ('奖', None, [W('奖励', 'jiǎng lì', '장려·포상'), W('奖学金', 'jiǎng xué jīn', '장학금')]),
    '粧': ('妆', None, [W('化妆', 'huà zhuāng', '화장하다'), W('化妆品', 'huà zhuāng pǐn', '화장품')]),
    '淨': ('净', None, [W('干净', 'gān jìng', '깨끗하다'), W('净化', 'jìng huà', '정화하다')]),
    '弔': ('吊', None, [W('吊唁', 'diào yàn', '조의를 표하다'), W('凭吊', 'píng diào', '추도하다')]),
    '卽': ('即', None, [W('立即', 'lì jí', '즉시'), W('即使', 'jí shǐ', '설령 ~일지라도')]),
    '眞': ('真', None, [W('真的', 'zhēn de', '정말'), W('认真', 'rèn zhēn', '진지하다')]),
    '鎭': ('镇', None, [W('镇静', 'zhèn jìng', '진정·침착'), W('城镇', 'chéng zhèn', '성읍·도시')]),
    '姪': ('侄', None, [W('侄子', 'zhí zi', '조카(남자)'), W('侄女', 'zhí nǚ', '조카딸')]),
    '讚': ('赞', None, [W('称赞', 'chēng zàn', '칭찬하다'), W('赞成', 'zàn chéng', '찬성하다')]),
    '慙': ('惭', None, [W('惭愧', 'cán kuì', '부끄럽다'), W('羞惭', 'xiū cán', '부끄러워하다')]),
    '窓': ('窗', None, [W('窗户', 'chuāng hu', '창문'), W('同窗', 'tóng chuāng', '동창')]),
    '淸': ('清', None, [W('清楚', 'qīng chu', '분명하다'), W('清洁', 'qīng jié', '청결하다')]),
    '靑': ('青', None, [W('青年', 'qīng nián', '청년'), W('青少年', 'qīng shào nián', '청소년')]),
    '値': ('值', None, [W('价值', 'jià zhí', '가치'), W('值得', 'zhí dé', '~할 만하다')]),
    '沈': ('沉', 'chén', [W('沉默', 'chén mò', '침묵'), W('沉没', 'chén mò', '침몰하다')]),
    '歎': ('叹', None, [W('叹气', 'tàn qì', '한숨 쉬다'), W('感叹', 'gǎn tàn', '감탄하다')]),
    '鬪': ('斗', None, [W('战斗', 'zhàn dòu', '전투'), W('斗争', 'dòu zhēng', '투쟁')]),
    '亥': (None, None, [W('亥时', 'hài shí', '해시(밤 9~11시)'), W('辛亥', 'xīn hài', '신해(간지)')]),
    '鄕': ('乡', None, [W('家乡', 'jiā xiāng', '고향'), W('乡下', 'xiāng xià', '시골')]),
    '絃': ('弦', None, [W('琴弦', 'qín xián', '악기 줄'), W('弦乐', 'xián yuè', '현악')]),
    '戱': ('戏', None, [W('游戏', 'yóu xì', '게임'), W('戏剧', 'xì jù', '연극')]),
}


def main():
    s = SRC.read_text(encoding='utf-8')
    assert s.startswith(TOKEN)
    arr = json.JSONDecoder().raw_decode(s[len(TOKEN):])[0]
    by = {h['trad']: h for h in arr}
    empty = [h['trad'] for h in arr if not h.get('zhWords')]
    missing_plan = [t for t in empty if t != '畓' and t not in FILL]
    assert not missing_plan, '계획에 없는 빈 zhWords: %r' % missing_plan
    changed = []
    for trad, (simp, py, words) in FILL.items():
        h = by[trad]
        if not h.get('zhWords'):
            h['zhWords'] = words
        if simp and h.get('simp') != simp:
            changed.append(('simp', trad, h.get('simp'), simp))
            h['simp'] = simp
        if py and h.get('pinyin') != py:
            changed.append(('pinyin', trad, h.get('pinyin'), py))
            h['pinyin'] = py
    out = TOKEN + json.dumps(arr, ensure_ascii=False, separators=(',', ':')) + ';\n'
    SRC.write_text(out, encoding='utf-8')
    still = [h['trad'] for h in arr if not h.get('zhWords')]
    print('zhWords filled:', sum(1 for t in FILL if FILL[t][2]), 'still empty:', still)
    print('simp/pinyin corrected:', len(changed))
    for c in changed:
        print('  ', c)
    print('bytes', len(out.encode('utf-8')))


if __name__ == '__main__':
    main()
