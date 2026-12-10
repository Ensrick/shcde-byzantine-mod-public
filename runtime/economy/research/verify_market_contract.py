"""Offline native/XAML contract checks for the Medium manual-market integration.
No game process is started; assembly callsites are separately audited with il-audit.
"""
from pathlib import Path
import hashlib,json,struct
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
GAME=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
NATIVE=GAME/'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'
ASSEMBLY=GAME/'Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll'
data=NATIVE.read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(data)=='fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
pe=struct.unpack_from('<I',data,0x3c)[0]; sections=[]
for n in range(struct.unpack_from('<H',data,pe+6)[0]):
 p=pe+24+struct.unpack_from('<H',data,pe+20)[0]+40*n
 size,rva,rawsize,raw=struct.unpack_from('<IIII',data,p+8);sections.append((rva,size,rawsize,raw))
def read(rva,n):
 for va,size,rawsize,raw in sections:
  if va<=rva<va+max(size,rawsize):return data[raw+rva-va:raw+rva-va+n]
 raise ValueError(hex(rva))
order=list(struct.unpack('<21i',read(0x312070,84)))
assert order==[12,11,13,3,14,9,16,10,2,4,6,8,17,19,21,18,20,22,23,24,-1]
assert read(0xd7298,5)==bytes.fromhex('ba1a000000') # successful native buy/sell -> sound 26
assert 0xd72a9+struct.unpack('<i',read(0xd72a5,4))[0]==0x2940
assert sha(read(0x2940,22))=='a0eb82aefe6695268766625b7854af6ad61453f1ad3192a7c04b80e9fb60db24'
assert read(0xd709d,5)==bytes.fromhex('bb05000000') # native Shift multiplier
assert read(0xd71e0,3)==bytes.fromhex('8d049b') # five-unit base lot
xamlpath=ROOT.parent/'shcde-script-extender/deps/Override/Assets/GUI/XAMLResources/HUD_Buildings.xaml'
xaml=xamlpath.read_text(encoding='utf-8-sig')
panel=ET.tostring(next(e for e in ET.fromstring(xaml).iter() if e.get('Name')=='TradingTradePanel'),encoding='unicode')
# Actual existing controls/bindings must supply these; Medium does not reconstruct their layout.
for name in ['TradePrevGood','TradeNextGood','TradeBuy','TradeSell','Trade_GoTo_Auto','ButtonBackToTradepost5']:
 assert 'Name="'+name+'"' in panel,name
for binding in ['AllStoredGoods[15]','TradeGoldImage','TradeGoodsAmountText','BuySellFontSize','ButtonCycleTradeGoodsTypeCommand','ButtonBuySellCommand']:
 assert binding in panel,binding
source=(ROOT/'runtime/economy/armorer-ui/MediumMarketPanel.cs').read_text()
assert 'new Grid' not in source and 'CopyButton' not in source
assert 'gold.Text' not in source and 'Label("Medium armor"' not in source
for method in ['ButtonBuySell','ButtonCycleTradeGoodsType','ButtonNewTradeGoodsType','ButtonNewTradeType','ButtonExtendedFeaturesFunction','NoesisGUIUpdateChecksInGame']:
 assert '"'+method+'"' in source,method
receipt={'schema':'medium_market_native_contract/1','native_sha256':sha(data),'managed_sha256':sha(ASSEMBLY.read_bytes()),'native_xaml_sha256':sha(xamlpath.read_bytes()),
 'native_cycle_table_rva':'0x312070','native_order':order,'pitch_ui_alias':'8 -> 7',
 'native_previous_rva':'0xCFD60','native_next_rva':'0xCF7E0','native_trade_validation_rva':'0xD7080',
 'successful_trade_sound_call_rva':'0xD7298','legacy_sound_id':26,'sound_wrapper_rva':'0x2940','sound_wrapper_sha256':sha(read(0x2940,22)),
 'native_lot':5,'shift_multiplier':5,'market_source_sha256':sha(source.encode()),
 'coverage':'Offline PE bytes/cycle table, success sound call, native XAML controls/bindings and absence of replacement trade overlay. No runtime UI or audio observation.'}
(HERE/'market_native_contract.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Native market contract verified: cycle, 5/25 lots, legacy trade sound, native gold and command bindings; no duplicate trade grid.')
