from pathlib import Path
import zipfile, hashlib, json, struct
root=Path(__file__).resolve().parents[1]
archive=root/'design/debut-brand-assets.zip'
assets=root/'cloudflare/public'
expected={
'ogp-v2.png':(1200,630,'20563fdc6a47d20b6654682538b5e83836dbb3607f712e287ed47b16d59af370'),
'icon-192-v2.png':(192,192,'02f3870ba0350e94515f61608883586bde87f816619cfcb4821b56469f4cf253'),
'icon-512-v2.png':(512,512,'d1f5ddd08d4bf9307704611f67882b80af2bf403bab7c5d5afe8c8bd85c0252c'),
'icon-maskable-v2.png':(512,512,'512f83e6f4a0bfb7b2a351b4b8bae26dc4440d12ce045a141fad5fc4bcb90cf0'),
'apple-touch-icon-v2.png':(180,180,'642aee11f0a9b7ee44dc95c4b876218a69e935f11e350bb7df47d95b8eea0a15'),
'welcome-banner.webp':(1536,512,'55ffe08bebc831d315e452ecb73a1fc8f4fa456542e43dde3fc798f33e8d4bc6')}
assert archive.stat().st_size<4_000_000
with zipfile.ZipFile(archive) as z:
    assert len(z.infolist())==len(expected) and set(z.namelist())==set(expected)
    data={}
    for name,(w,h,sha) in expected.items():
        assert z.getinfo(name).file_size<2_000_000
        raw=z.read(name)
        assert hashlib.sha256(raw).hexdigest()==sha, name
        if name.endswith('.png'):
            assert raw[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',raw[16:24])==(w,h),name
        else:
            assert raw[:4]==b'RIFF' and raw[8:12]==b'WEBP'
        data[name]=raw
for name,raw in data.items():(assets/name).write_bytes(raw)
mapping={'ogp-v1.png':'ogp-v2.png','icon-192.png':'icon-192-v2.png','icon-512.png':'icon-512-v2.png','icon-maskable.png':'icon-maskable-v2.png','apple-touch-icon.png':'apple-touch-icon-v2.png'}
for path in ['cloudflare/public/index.html','cloudflare/public/manifest.webmanifest','tests/pwa_assets.py','tests/birthday_smoke.py']:
    p=root/path;s=p.read_text()
    for old,new in mapping.items():s=s.replace(old,new)
    s=s.replace('月とカレンダーのロゴ、noteデビューカレンダー、記念日で、繋がろう。','三日月と星空の下、王子とデビュー記念日のカレンダー。')
    p.write_text(s)
# Retain legacy asset URLs for already-installed apps; add the new filenames.
p=root/'cloudflare/src/birthdays.mjs';s=p.read_text()
needle="'/welcome-banner.webp'"
add=','.join("'/" + n + "'" for n in mapping.values())
if "'/ogp-v2.png'" not in s:
    assert needle in s
    s=s.replace(needle,needle+','+add,1)
p.write_text(s)
print('ARTWORK VERIFIED AND ACTIVATED',len(data))
