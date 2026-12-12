CREATE TABLE IF NOT EXISTS birthdays (
 id TEXT PRIMARY KEY COLLATE NOCASE,
 name TEXT NOT NULL,
 month INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
 day INTEGER NOT NULL CHECK(day BETWEEN 1 AND CASE month WHEN 2 THEN 29 WHEN 4 THEN 30 WHEN 6 THEN 30 WHEN 9 THEN 30 WHEN 11 THEN 30 ELSE 31 END),
 source TEXT NOT NULL CHECK(source IN ('town','self')),
 manage_hash TEXT,
 CHECK((source='town' AND manage_hash IS NULL) OR (source='self' AND manage_hash IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS birthdays_day ON birthdays(month,day,id);
CREATE TABLE IF NOT EXISTS registration_budget(day TEXT PRIMARY KEY, used INTEGER NOT NULL);
CREATE TRIGGER IF NOT EXISTS birthday_budget BEFORE INSERT ON birthdays WHEN NEW.source='self' BEGIN
 INSERT INTO registration_budget(day,used) VALUES(date('now','+9 hours'),1) ON CONFLICT(day) DO UPDATE SET used=used+1;
 SELECT CASE WHEN (SELECT used FROM registration_budget WHERE day=date('now','+9 hours'))>500 THEN RAISE(ABORT,'daily registration limit') END;
 DELETE FROM registration_budget WHERE day<date('now','-7 days');
END;
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('hono9556','Hono',6,24,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('yume_suisho','水晶ゆめ',3,25,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('fresh_loris1944','名前もと',6,17,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('airoumu_rin','凛',7,5,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('akari_seaart','赤髪のあかり',7,20,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('sui_ai_drawing','スイ',8,1,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('digital_sashimi','デジさしみ',8,25,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('prettyracoon_c','ちびたぬき',8,26,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('wise_rat6355','雪綴ゆき',8,31,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('ai_08creator','茉白トキ',9,4,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('yokayoka5103','まるよか',9,10,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('aiby_masuhiyo','あいびより。',10,7,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('juicy_flea5682','くみっきー',11,13,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('kan_mina867','Mina',12,20,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('tenkai_notes','天界記録',1,31,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('ojisan_chinpan','ちんぱん',2,7,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('vivid_honest7436','ルミエル．Ｈ',3,24,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('noble_yarrow4431','止まらない総務ママ',4,13,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('mulcombox','マツリカ',5,18,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('holy_zebra4796','真智｜machi',5,21,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('lithe_murre6431','花乃（かの）',6,16,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('fashion_life01','マミー',6,29,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('gifted_owl2148','こじまる',7,3,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('late_mugi6','らて',8,5,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('lofty_eagle5366','久世 拓弥',8,22,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('nisetarzan','マボロシプロレス',8,22,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('saigo_wa_kan','山田、最後は勘。',8,24,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('nero_notelover','ネロ🌙',8,25,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('lazyreiji1228','イズミ',8,25,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('zoohones','zoo',8,26,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('hip_badger4262','ウタ',8,27,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('kanu2434','KANU',8,27,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('good_ixia6698','堂安咲和',8,29,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('nori_mochi2026','のりもち',8,31,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('fukurai_mone','福来モネ',8,31,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('fcs_homecenter','伊藤ポップ',9,4,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('00irea00','紡えり',9,5,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('galatea_note','がらてあ',9,5,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('kuromame_tsumugi','黒豆つむぎ',9,19,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('miyavin03','mman.｜ままん。',9,21,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('okashina_cycle','みんとのみ',10,3,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('soh_style_work','まりも',10,5,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('mute_mink3681','賢者スタン',10,7,'town',NULL);
INSERT OR IGNORE INTO birthdays(id,name,month,day,source,manage_hash) VALUES('sharotto','シャーロット',10,8,'town',NULL);
