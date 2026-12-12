CREATE TABLE IF NOT EXISTS birthdays (
 id TEXT PRIMARY KEY COLLATE NOCASE,
 name TEXT NOT NULL,
 month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
 day INTEGER NOT NULL CHECK(day BETWEEN 1 AND CASE month WHEN 2 THEN 29 WHEN 4 THEN 30 WHEN 6 THEN 30 WHEN 9 THEN 30 WHEN 11 THEN 30 ELSE 31 END),
 source TEXT NOT NULL CHECK(source IN ('town','self')),
 article_url TEXT NOT NULL UNIQUE,
 article_key TEXT NOT NULL UNIQUE,
 manage_hash TEXT,
 CHECK((source='town' AND manage_hash IS NULL) OR (source='self' AND manage_hash IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS birthdays_day ON birthdays(month,day,id);
CREATE TABLE IF NOT EXISTS lookup_budget(day TEXT PRIMARY KEY, used INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lookup_stop(id INTEGER PRIMARY KEY CHECK(id=1), until_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS registration_budget(day TEXT PRIMARY KEY, used INTEGER NOT NULL);
CREATE TRIGGER IF NOT EXISTS birthday_budget BEFORE INSERT ON birthdays WHEN NEW.source='self' BEGIN
 INSERT INTO registration_budget(day,used) VALUES(date('now','+9 hours'),1) ON CONFLICT(day) DO UPDATE SET used=used+1;
 SELECT CASE WHEN (SELECT used FROM registration_budget WHERE day=date('now','+9 hours'))>500 THEN RAISE(ABORT,'daily registration limit') END;
 DELETE FROM registration_budget WHERE day<date('now','-7 days');
END;
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('hono9556','Hono',6,24,'town','https://note.com/hono9556/n/n0604bea009d7','n0604bea009d7',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('yume_suisho','水晶ゆめ',3,25,'town','https://note.com/yume_suisho/n/ncbf5abfd3ac9','ncbf5abfd3ac9',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('fresh_loris1944','名前もと',6,17,'town','https://note.com/fresh_loris1944/n/ncba30cce402d','ncba30cce402d',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('airoumu_rin','凛',7,5,'town','https://note.com/airoumu_rin/n/nd8ed7d4842ae','nd8ed7d4842ae',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('akari_seaart','赤髪のあかり',7,20,'town','https://note.com/akari_seaart/n/n2ff5ad67e79a','n2ff5ad67e79a',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('sui_ai_drawing','スイ',8,1,'town','https://note.com/sui_ai_drawing/n/n9a15b0775bdf','n9a15b0775bdf',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('digital_sashimi','デジさしみ',8,25,'town','https://note.com/digital_sashimi/n/n94d1b77fa2e5','n94d1b77fa2e5',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('prettyracoon_c','ちびたぬき',8,26,'town','https://note.com/prettyracoon_c/n/n2d5c984736b4','n2d5c984736b4',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('wise_rat6355','雪綴ゆき',8,31,'town','https://note.com/wise_rat6355/n/n2fe7eb989099','n2fe7eb989099',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('ai_08creator','茉白トキ',9,4,'town','https://note.com/ai_08creator/n/n5e28a99aa2d2','n5e28a99aa2d2',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('yokayoka5103','まるよか',9,10,'town','https://note.com/yokayoka5103/n/n2c2d2a93333b','n2c2d2a93333b',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('aiby_masuhiyo','あいびより。',10,7,'town','https://note.com/aiby_masuhiyo/n/nb44d0090a9c5','nb44d0090a9c5',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('juicy_flea5682','くみっきー',11,13,'town','https://note.com/juicy_flea5682/n/nc11e062cfc9a','nc11e062cfc9a',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('kan_mina867','Mina',12,20,'town','https://note.com/kan_mina867/n/n19344b43ba17','n19344b43ba17',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('tenkai_notes','天界記録',1,31,'town','https://note.com/tenkai_notes/n/nc3be2ec0624c','nc3be2ec0624c',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('ojisan_chinpan','ちんぱん',2,7,'town','https://note.com/ojisan_chinpan/n/nd849ffa759a1','nd849ffa759a1',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('vivid_honest7436','ルミエル．Ｈ',3,24,'town','https://note.com/vivid_honest7436/n/n3da20a952fd3','n3da20a952fd3',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('noble_yarrow4431','止まらない総務ママ',4,13,'town','https://note.com/noble_yarrow4431/n/nd1a7ce957ea1','nd1a7ce957ea1',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('mulcombox','マツリカ',5,18,'town','https://note.com/mulcombox/n/n62ca69dfcda6','n62ca69dfcda6',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('holy_zebra4796','真智｜machi',5,21,'town','https://note.com/holy_zebra4796/n/nc03cdcf168dd','nc03cdcf168dd',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('lithe_murre6431','花乃（かの）',6,16,'town','https://note.com/lithe_murre6431/n/ndc0f8b943353','ndc0f8b943353',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('fashion_life01','マミー',6,29,'town','https://note.com/fashion_life01/n/n1c33eabeaf40','n1c33eabeaf40',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('gifted_owl2148','こじまる',7,3,'town','https://note.com/gifted_owl2148/n/n2c4f466ee673','n2c4f466ee673',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('late_mugi6','らて',8,5,'town','https://note.com/late_mugi6/n/n4b5f7f9fa8bc','n4b5f7f9fa8bc',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('lofty_eagle5366','久世 拓弥',8,22,'town','https://note.com/lofty_eagle5366/n/n39c2a199411f','n39c2a199411f',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('nisetarzan','マボロシプロレス',8,22,'town','https://note.com/nisetarzan/n/nccb7338ceb79','nccb7338ceb79',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('saigo_wa_kan','山田、最後は勘。',8,24,'town','https://note.com/saigo_wa_kan/n/n8ddccb9e5ba4','n8ddccb9e5ba4',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('nero_notelover','ネロ🌙',8,25,'town','https://note.com/nero_notelover/n/ne4843208abbe','ne4843208abbe',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('lazyreiji1228','イズミ',8,25,'town','https://note.com/lazyreiji1228/n/n9cbf9c97d1f3','n9cbf9c97d1f3',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('zoohones','zoo',8,26,'town','https://note.com/zoohones/n/n56a862323bf6','n56a862323bf6',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('hip_badger4262','ウタ',8,27,'town','https://note.com/hip_badger4262/n/nc22faf5fc979','nc22faf5fc979',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('kanu2434','KANU',8,27,'town','https://note.com/kanu2434/n/nb060657794b8','nb060657794b8',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('good_ixia6698','堂安咲和',8,29,'town','https://note.com/good_ixia6698/n/n72ba36fb12af','n72ba36fb12af',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('nori_mochi2026','のりもち',8,31,'town','https://note.com/nori_mochi2026/n/n5c9045cedfdd','n5c9045cedfdd',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('fukurai_mone','福来モネ',8,31,'town','https://note.com/fukurai_mone/n/n84ef5a066579','n84ef5a066579',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('fcs_homecenter','伊藤ポップ',9,4,'town','https://note.com/fcs_homecenter/n/nd9d6428bc726','nd9d6428bc726',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('00irea00','紡えり',9,5,'town','https://note.com/00irea00/n/n7198c13191c5','n7198c13191c5',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('galatea_note','がらてあ',9,5,'town','https://note.com/galatea_note/n/nb00dd9c9b776','nb00dd9c9b776',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('kuromame_tsumugi','黒豆つむぎ',9,19,'town','https://note.com/kuromame_tsumugi/n/n9f54dc5c2bbb','n9f54dc5c2bbb',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('miyavin03','mman.｜ままん。',9,21,'town','https://note.com/miyavin03/n/n609d989e74f8','n609d989e74f8',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('okashina_cycle','みんとのみ',10,3,'town','https://note.com/okashina_cycle/n/n8fa02e571724','n8fa02e571724',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('soh_style_work','まりも',10,5,'town','https://note.com/soh_style_work/n/n985b25e099a6','n985b25e099a6',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('mute_mink3681','賢者スタン',10,7,'town','https://note.com/mute_mink3681/n/n270e1714839f','n270e1714839f',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES('sharotto','シャーロット',10,8,'town','https://note.com/sharotto/n/n9456348406ab','n9456348406ab',NULL);
