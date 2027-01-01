import {DAYS} from './data.js'; import * as D from './data.js';
export {DAYS};
const L = k => ({ g: D.SPOTS[k].g, n: D.SPOTS[k].n, cn: D.SPOTS[k].cn, meta: D.SPOTS[k].meta });
// site：所在片区；p：片区内坐标(米)；h：标签高度；cam：[距离, 俯角, 方位, 看向的高度]
export const SPOTS = {
  hotel: { ...L('hotel'), site: 'jamsil', p: [355, -231], h: 136, cam: [620, 1.24, -.7, 60] }, tower: { ...L('tower'), site: 'jamsil', p: [41, -82], h: 562, cam: [1750, 1.27, .75, 235] }, lotte: { ...L('lotte'), site: 'jamsil', p: [-194, 330], h: 62, cam: [430, 1.12, .55, 22] },
  myeong: { ...L('myeong'), site: 'myeong', p: [-106, -533], h: 48, cam: [560, .98, .5, 10] }, galaxy: { ...L('galaxy'), site: 'galaxy', p: [0, 0], h: 44, cam: [300, 1.17, .3, 12] }, everland: { ...L('everland'), site: 'everland', p: [10, 420], h: 66, cam: [560, 1.1, .35, 18] },
  suwon: { ...L('suwon'), site: 'suwon', p: [5, -23], h: 74, r: 78, cam: [560, .84, .4, 20] }, bounce: { ...L('bounce'), site: 'bounce', p: [-127, -22], h: 80, r: 110, cam: [480, .95, -.9, 20] }, berry: { ...L('berry'), site: 'berry', p: [0, 0], h: 14, cam: [260, 1.05, .5, 4] },
  hyundai: { ...L('hyundai'), site: 'yeouido', p: [196, 4], h: 76, cam: [900, 1.17, 1.2, 90] }, seouldal: { ...L('seouldal'), site: 'yeouido', p: [-332, -7], h: 122, cam: [620, 1.24, -.75, 72] },
  mart: { cn: 'Lotte Mart 松坡店', meta: 'Google 4.0 · Naver 4.35 · 每天 10:00–23:00 · 开回酒店约 6 分钟', g: 'https://www.google.com/maps/place/LOTTE+MART+Songpa/data=!3m1!4b1!4m4!3m3!1s0x357ca58dcc5a39c1:0x4b416ce878870b74!16s%2Fg%2F1tgw_zh7!20s8Q99F4R9%2BM5V', n: 'https://m.place.naver.com/place/11583140/home?locale=zh_CN' },
  mart1: { cn: 'Emart 明逸店', meta: 'Google 4.4 · Naver 4.32 · 每天 10:00–23:00 · 开回酒店约 11 分钟', g: 'https://www.google.com/maps/place/%EC%9D%B4%EB%A7%88%ED%8A%B8+%EB%AA%85%EC%9D%BC%EC%A0%90/data=!4m8!1m2!2m1!1sEmart+Myeongil!3m4!1s0x357cb1006871cd4b:0x162e930966898c66!15sCg5FbWFydCBNeWVvbmdpbFoQIg5lbWFydCBteWVvbmdpbJIBC2h5cGVybWFya2V04AEA!16s%2Fg%2F11ltrv__q_!20s8Q99H534%2BWC3', n: 'https://m.place.naver.com/place/11605009/home?locale=zh_CN' }
};
export const EXTRA = { myeong: [['nseoul', [178, 755]]] };
export const NAMES = { jamsil: [['KT 松坡大楼', [395, -251], 134], ['石村湖', [150, 330], 6], ['乐天世界购物中心', [177, -215], 62], ['乐天世界（室内）', [-350, 60], 58]], yeouido: [['Parc1 双塔', [96, -67], 334], ['IFC 首尔', [-32, 111], 290], ['全经联会馆', [-554, 425], 252]], myeong: [['N 首尔塔', [178, 755], 246], ['南山', [-60, 560], 60], ['明洞圣堂', [97, -588], 58]], galaxy: [], everland: [['T Express 木质过山车', [-60, 440], 62], ['环球市集', [90, -120], 50], ['加勒比湾', [-163, -376], 24]], suwon: [], bounce: [], berry: [] };
