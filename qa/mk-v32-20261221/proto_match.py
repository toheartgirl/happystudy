# -*- coding: utf-8 -*-
import json, re, collections
d=json.load(open('full_v31.json'))
Q=d['all']; STUDY={s['id']:s for s in d['study']}

RULES = [
 # grammar
 {'id':'s1','area':'grammar','tags':['품사','품사와 성분','조사','수사','부사'],'unit':r'품사|조사|수사|부사', 'kw':r'품사|체언|용언|수식언|독립언|관계언|명사|대명사|형용사|관형사|감탄사'},
 {'id':'s2','area':'grammar','tags':['문장 성분','문장 호응','문장 짜임','부사어','서술어의 자릿수'],'unit':r'문장 성분|문장 성분의|서술어의 자릿수|호응', 'kw':r'문장 성분|주어|서술어|목적어|보어|관형어|부사어|독립어|호응'},
 {'id':'s3','area':'grammar','tags':['문장의 짜임','홑문장과 겹문장','겹문장','이어진 문장'],'unit':r'홑문장|겹문장|문장의 종류', 'kw':r'홑문장|겹문장|이어진 문장|안긴 문장'},
 {'id':'s4','area':'grammar','tags':['음운 변동','비음화','유음화','구개음화','된소리되기','끝소리 규칙','음운의 첨가'],'unit':r'음운 변동', 'kw':r'음운 변동|비음화|유음화|구개음화|된소리되기|끝소리 규칙|축약|첨가'},
 {'id':'s5','area':'grammar','tags':['주체 높임','객체 높임','상대 높임','높임 어휘','높임 표현','높임의 호응','높임'],'unit':r'높임법|높임', 'kw':r'높임|하십시오체|해요체|께서|-시-'},
 {'id':'s6','area':'grammar','tags':['피동','사동','피동·사동','이중 피동'],'unit':r'피동|사동', 'kw':r'피동|사동|이중 피동|-어지다'},
 {'id':'s16','area':'grammar','tags':['모음 체계','자음 체계','음운의 수','음절 구조','음운 체계','음절'],'unit':r'음운 체계|음절', 'kw':r'자음|모음|음절|단모음|이중모음|예사소리|거센소리|비음|유음'},
 {'id':'s17','area':'grammar','tags':['용언의 활용','불규칙 활용','어미'],'unit':r'용언의 활용|어미의 종류', 'kw':r'불규칙|활용|어간|어미'},
 {'id':'s18','area':'grammar','tags':['이어진 문장','홑문장과 겹문장','안긴 문장','겹문장','문장 짜임','문장의 짜임'],'unit':r'겹문장|안긴 문장|이어진 문장', 'kw':r'안긴 문장|이어진 문장|명사절|관형절|부사절|서술절|대등|종속'},
 {'id':'s19','area':'grammar','tags':['시제','상','부정 표현','인용 표현','인용과 높임','문법 요소'],'unit':r'시제|부정 표현|인용|문법 요소|시간 표현', 'kw':r'시제|부정|인용|진행|상태|-고 있다|-어 있다|-겠-|-더-'},
 {'id':'s20','area':'grammar','tags':['높임법','높임 표현'],'unit':r'높임법 심화|높임의 실제', 'kw':r'간접 높임|압존|높임법|연세|댁|진지|여쭈다|뵙다|모시다|드리다'},
 {'id':'s21','area':'grammar','tags':['옛말 표기','선어말어미','방점','옛말의 특징','중세 국어','훈민정음','옛말 어휘','옛글 독해','중세 국어 문헌'],'unit':r'중세 국어|훈민정음|옛말', 'kw':r'중세 국어|아래아|방점|선어말어미|옛말|훈민정음|모음 조화|옛글'},
 {'id':'s22','area':'grammar','tags':['맞춤법','두음 법칙','사이시옷','띄어쓰기','준말','로서·로써','데·대'],'unit':r'맞춤법|띄어쓰기|두음|사이시옷', 'kw':r'맞춤법|두음 법칙|사이시옷|띄어쓰기|준말|로서|로써'},
 {'id':'s23','area':'grammar','tags':['로마자 표기법','외래어 표기법'],'unit':r'로마자|외래어', 'kw':r'로마자|외래어'},
 {'id':'s24','area':'grammar','tags':['형태소','어근','접사','합성어','파생어','접미사','합성어의 짜임'],'unit':r'형태소|단어의 형성', 'kw':r'형태소|어근|접사|합성어|파생어|어절'},
 {'id':'s25','area':'grammar','tags':['언어의 특성','담화'],'unit':r'언어의 특성|담화', 'kw':r'언어의 특성|담화|기호성|창조성|역사성|사회성|공손성'},
 # literature
 {'id':'s7','area':'literature','tags':['표현법'],'unit':r'표현법', 'kw':r'비유|직유|은유|의인|활유|대유'},
 {'id':'s8','area':'literature','tags':['변화법'],'unit':r'변화법', 'kw':r'반어|역설|설의|대구|도치|반복|변화법'},
 {'id':'s9','area':'literature','tags':['심상'],'unit':r'심상|운율', 'kw':r'심상|운율|음보|음수율|압운|공감각'},
 {'id':'s10','area':'literature','tags':['시점','서술자'],'unit':r'시점', 'kw':r'시점|1인칭|3인칭|서술자|전지적|관찰자'},
 {'id':'s11','area':'literature','tags':['갈등','갈등의 성격','구성','구성의 기능','복선','결말','결말의 의미'],'unit':r'구성|갈등', 'kw':r'구성|갈등|복선|발단|전개|위기|절정|결말'},
 {'id':'s26','area':'literature','tags':['시어의 의미','정서·태도','시적 화자','정서','화자의 태도','태도','정서 파악','정서·처지','시어의 기능','시어 이해','시상 전개','감상'],'unit':r'시', 'kw':r'화자|정서|태도|어조|시어'},
 {'id':'s27','area':'literature','tags':[],'unit':r'변화법과 강조법', 'kw':r'강조|점층|반어|역설|설의|대구|도치|반복'},
 {'id':'s28','area':'literature','tags':['인물','인물의 심리','인물의 말','인물의 태도','인물의 의도','서술상 특징','서술 방식','소재의 역할','배경','배경 이해','배경·상황','인과 파악','내용 확인','내용 이해','작품 이해','세부 내용','추론','문맥 의미','표현의 효과','표현 방식','표현 파악','제목의 의미','의미 파악','감상','주제','주제 파악','표현상 특징'],'unit':r'소설|수필', 'kw':r'인물|사건|배경|서술상 특징|서술 방식|복선|갈등|소재|결말'},
 {'id':'s29','area':'literature','tags':[],'unit':r'극|희곡|수필', 'kw':r'희곡|무대|방백|독백|지시문|수필'},
 {'id':'s30','area':'literature','tags':['시조의 짜임','갈래의 특성'],'unit':r'고전 시가|시조|가사|향가|고려가요|악장|하여가|청산별곡|한산도|단심가|사미인곡|오우가|강호사시가|이화에|이 몸|가노라|국화야|두터비|동짓달|흥망이|찬기파랑가|서경별곡|서동요|제망매가|상춘곡|이화우', 'kw':r'시조|가사|향가|고려가요|악장|평시조|사설시조|연시조|3장 6구|초장|중장|종장|율격|향찰'},
 {'id':'s31','area':'literature','tags':['갈래 구분'],'unit':r'고전 소설|춘향전|홍길동전|토끼전|심청전|박씨전|장끼전|콩쥐팥쥐전|배비장전|구운몽|장화홍련전|판소리', 'kw':r'고전 소설|판소리계|권선징악|이본|전기적|춘향|홍길동|토끼|심청|박씨|장끼|콩쥐|배비장|구운몽|장화홍련'},
 {'id':'s32','area':'literature','tags':['갈래','갈래 구분','갈래의 특성','갈래·특징'],'unit':r'갈래', 'kw':r'서정|서사|교술|문학 갈래|갈래'},
 {'id':'s33','area':'literature','tags':[],'unit':r'현대|창작', 'kw':r'현대시|현대 소설|시대|맥락|창작'},
 # reading
 {'id':'s12','area':'reading','tags':['설명문','논설문'],'unit':r'설명문|논설문', 'kw':r'설명문|논설문'},
 {'id':'s13','area':'reading','tags':['문맥 의미','지시 대상','접속어','빈칸'],'unit':r'문맥|지시어', 'kw':r'문맥|지시어|지시 대상|대응|낱말 뜻|접속어'},
 {'id':'s14','area':'reading','tags':['주제','추론','핵심 내용','제목'],'unit':r'주제|추론|핵심 내용', 'kw':r'주제|추론|핵심 내용|중심 생각|제목|함축'},
 {'id':'s15','area':'reading','tags':[],'unit':r'낯선 개념|오버투어리즘|그린워싱|다크 패턴', 'kw':r'오버투어리즘|그린워싱|다크 패턴|낯선 개념'},
 {'id':'s34','area':'reading','tags':['전개 방식','설명 방법'],'unit':r'설명 방식', 'kw':r'설명 방식|설명 방법|정의|예시|비교|대조|분류|인과|과정|분석'},
 {'id':'s35','area':'reading','tags':['주장'],'unit':r'논증', 'kw':r'논증|주장|연역|귀납|유추|권위|근거|사례'},
 {'id':'s36','area':'reading','tags':[],'unit':r'글의 구조', 'kw':r'글의 구조|두괄|미괄|양괄|중괄|첫 문단|마지막 문단'},
 {'id':'s37','area':'reading','tags':['문맥 의미','접속어','지시 대상'],'unit':r'문맥|지시어|접속어', 'kw':r'지시어|접속어|대응|생략|낱말|문맥'},
 {'id':'s38','area':'reading','tags':['사실과 의견','관점 파악','내용 적용'],'unit':r'사실과 의견|추론과 평가', 'kw':r'사실|의견|평가|전제|함축|관점'},
 {'id':'s39','area':'reading','tags':[],'unit':r'매체', 'kw':r'매체|그래프|통계|자료|비율|표본|광고|통합'},
 # vocab
 {'id':'s40','area':'vocab','tags':['고유어','고유어와 한자어','한자어','외래어'],'unit':r'고유어|한자어|외래어|어휘의 체계', 'kw':r'고유어|한자어|외래어|혼종어|어휘의 체계'},
 {'id':'s41','area':'vocab','tags':['유의어','반의어','동음이의어','다의어','어휘 구분','단위','문맥 속 어휘','어휘의 의미'],'unit':r'의미 관계|다의어|동음이의어|어휘 관계', 'kw':r'다의어|동음이의어|유의어|반의어|상위어|하위어|의미 관계'},
 {'id':'s42','area':'vocab','tags':['관용구','관용 표현','관용','속담','사자성어','한자성어','고사성어'],'unit':r'관용|속담|사자성어', 'kw':r'관용구|속담|사자성어|한자성어|관용 표현'},
 {'id':'s43','area':'vocab','tags':['관용구','관용'],'unit':r'관용구', 'kw':r'관용구'},
 {'id':'s44','area':'vocab','tags':['속담'],'unit':r'속담', 'kw':r'속담'},
 {'id':'s45','area':'vocab','tags':['사자성어','한자성어','고사성어'],'unit':r'사자성어', 'kw':r'사자성어|한자성어|고사성어'},
 {'id':'s46','area':'vocab','tags':['맞춤법','외래어 표기','단위'],'unit':r'표기|맞춤법', 'kw':r'맞춤법|표기|소리|형태'},
]
AREA2CAT={'reading':'reading','literature':'literature','grammar':'grammar','vocab':'vocab'}
FALLBACK={'reading':['s12'],'literature':['s7'],'grammar':['s1'],'vocab':['s42']}

def match(q):
    area=q['area']
    text_bits = [q['tag'] or '', q['unit'] or '', q['q'] or '', q['why'] or '', q['note'] or '', (q['passage']['type'] if q.get('passage') else '')]
    full = ' '.join(text_bits)
    scored=[]
    for r in RULES:
        if r['area']!=area: continue
        s=0.0
        if q['tag'] in r['tags']: s+=8
        if r['unit'] and re.search(r['unit'], q['unit'] or ''): s+=5
        if r['kw']:
            if re.search(r['kw'], q['tag'] or ''): s+=3
            if re.search(r['kw'], q['unit'] or ''): s+=2
            if q.get('passage') and re.search(r['kw'], q['passage']['type'] or ''): s+=2
            c=len(re.findall(r['kw'], q['q'] or '')); s+=min(c,3)*1.0
            c=len(re.findall(r['kw'], q['why'] or '')); s+=min(c,3)*0.5
            c=len(re.findall(r['kw'], q['note'] or '')); s+=min(c,3)*0.5
        if s>0: scored.append((s,r['id']))
    scored.sort(key=lambda x:(-x[0], x[1]))
    top=[i for s,i in scored[:2] if s>=2.5]
    if not top: top=FALLBACK[area][:]
    return top, scored

cnt=collections.Counter(); pairs=collections.Counter(); low=[]
for q in Q:
    t,sc=match(q)
    cnt[t[0]]+=1; pairs[tuple(t)]+=1
    if len(t)<2 or (sc and sc[0][0]<5): low.append((q['id'], q['area'], q['tag'], q['unit'], t, sc[:2]))
print('top1 distribution:', dict(cnt))
print('cards never top1:', sorted(set(STUDY)-set(cnt)))
print('low count:', len(low))
for x in low[:25]: print('  LOW', x)
print('samples by tag:')
seen=set()
for q in Q:
    t,sc=match(q)
    key=(q['area'], q['tag'])
    if key in seen: continue
    seen.add(key)
    if len(seen)%9==0: print(' ', q['area'], q['tag'], '→', t, [round(s,1) for s,i in sc[:2]])
# check specific examples
for qid in ['iv10','iv38','iv39','g01','g17','h1l01','r1q1','v16','l1q1','h1g01']:
    q=[x for x in Q if x['id']==qid][0]
    print('CHECK', qid, q['area'], q['tag'], '|', q['unit'], '→', match(q))
