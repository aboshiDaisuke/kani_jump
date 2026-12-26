// 画面で使う小さな絵 (SVG)。HTML では <i data-icon="gear"></i> と書く。
// フェルトを切りぬいて重ねたように、線でふちどらず、色の面と影だけで描く。

const line = (d, w = 3.4) => `<path d="${d}" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;

const PATHS = {
  shell: '<path d="M12 21c-1.900 0-2.900-.7-3.300-1.600C4.900 17.200 2.400 14 2.400 10.300 2.400 6 6.700 3 12 3s9.600 3 9.600 7.300c0 3.700-2.500 6.900-6.300 9.100-.4.900-1.400 1.600-3.300 1.600z" fill="#d95f7c"/><path d="M12 19.700c-1.700 0-2.600-.6-3-1.500C5.400 16.200 3.200 13.300 3.200 10 3.200 6.200 7.100 3.500 12 3.500s8.800 2.700 8.800 6.500c0 3.300-2.200 6.200-5.800 8.200-.4.900-1.300 1.500-3 1.500z" fill="#ffa9ba"/><path d="M12 5.200V17M7.400 6.600L10.300 17M16.600 6.600L13.700 17M4.900 9.900l4 6.600M19.100 9.900l-4 6.600" fill="none" stroke="#e0718b" stroke-width="1.300" stroke-linecap="round"/>',
  crown: '<path d="M2.800 7.600c0-.9 1-1.400 1.700-.8L8 9.700l3.100-5c.4-.7 1.400-.7 1.800 0l3.100 5 3.500-2.900c.7-.6 1.700-.1 1.700.8L19.600 18H4.400z" fill="#f5b81f"/><path d="M4.400 17.500h15.200v2c0 .8-.7 1.500-1.500 1.500H5.900c-.8 0-1.500-.7-1.500-1.500z" fill="#d18a0b"/><circle cx="12" cy="14" r="1.900" fill="#c3161c"/><circle cx="7.300" cy="14.300" r="1.200" fill="#fff3d0"/><circle cx="16.700" cy="14.300" r="1.200" fill="#fff3d0"/>',
  gear: '<g fill="var(--metal)"><circle cx="12" cy="12" r="7.600"/><g><rect x="9.700" y="1.600" width="4.600" height="20.800" rx="1.700"/><rect x="9.700" y="1.600" width="4.600" height="20.800" rx="1.700" transform="rotate(60 12 12)"/><rect x="9.700" y="1.600" width="4.600" height="20.800" rx="1.700" transform="rotate(120 12 12)"/></g></g><circle cx="12" cy="12" r="5.600" fill="#b08c7a"/><circle cx="12" cy="12" r="2.900" fill="#fff3df"/>',
  // むぎわらぼうし
  hat: '<ellipse cx="12" cy="17.200" rx="11" ry="4.200" fill="#c98a2a"/><ellipse cx="12" cy="16.300" rx="11" ry="4" fill="#f6cc68"/><path d="M5.500 15.500C5.500 8.500 7.800 4 12 4s6.500 4.500 6.500 11.500c-1.500 1.300-11.500 1.300-13 0z" fill="#ffdf8e"/><path d="M5.600 13.200c2.500 1.300 10.300 1.300 12.800 0l.1 2.500c-1.500 1.500-11.500 1.500-13 0z" fill="#c3161c"/>',
  // 星のスタンプ帳
  list: '<rect x="3.500" y="3.600" width="17" height="18.400" rx="3" fill="#b0702c"/><rect x="5.300" y="5.600" width="13.400" height="14.600" rx="1.700" fill="#fffaf0"/><rect x="8" y="1.800" width="8" height="4.400" rx="1.900" fill="#d8232a"/><path d="M7.300 10.400l1.400 1.400 2.500-2.800M7.300 15.800l1.400 1.400 2.500-2.800" fill="none" stroke="#2d8a55" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M13.200 10.500h3.600M13.200 16h3.600" stroke="#c9a58c" stroke-width="2" stroke-linecap="round"/>',
  trophy: '<path d="M5.500 5H2.900c-.3 4.600 1.900 7 5.100 7.200M18.500 5h2.600c.3 4.600-1.900 7-5.100 7.200" fill="none" stroke="#d18a0b" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"/><path d="M10.300 13.500h3.400v5h-3.400z" fill="#d18a0b"/><path d="M5.400 2.800h13.200c.3 7.200-2 12.400-6.600 12.400S5.100 10 5.400 2.800z" fill="#f9c637"/><path d="M8 2.800h2.700c-.1 5 .5 8.900 1.300 12.400C9.200 13.800 7.700 9.200 8 2.800z" fill="#ffe591"/><rect x="6.300" y="18" width="11.400" height="4" rx="1.500" fill="#a4521c"/>',
  home: '<path d="M4.500 11h15v9c0 .9-.7 1.600-1.600 1.600H6.100c-.9 0-1.600-.7-1.600-1.600z" fill="#ffe3bd"/><path d="M12 2.300c.5 0 1 .2 1.400.6l8 7.700c.9.9.3 2.300-.9 2.300h-17c-1.200 0-1.800-1.400-.9-2.300l8-7.700c.4-.4.9-.6 1.400-.6z" fill="#d8232a"/><rect x="9.400" y="14.600" width="5.200" height="7" rx="1.500" fill="#a4521c"/>',
  share: '<circle cx="8.300" cy="8.700" r="3.900" fill="#f79db1"/><path d="M1.800 20.500c0-4.600 2.700-7.200 6.500-7.200s6.500 2.600 6.500 7.200z" fill="#f79db1"/><circle cx="16.600" cy="10.500" r="3.200" fill="#f8cf4a"/><path d="M11 20.500c0-4 2.200-6.200 5.600-6.200s5.600 2.200 5.600 6.200z" fill="#f8cf4a"/><path d="M17.500 1.600c.9-1.100 3.200-.6 3.200 1.200 0 1.400-1.700 2.600-3.200 3.700-1.500-1.100-3.200-2.300-3.200-3.700 0-1.800 2.300-2.300 3.200-1.200z" fill="#c3161c"/>',
  camera: '<rect x="2" y="6.200" width="20" height="14.300" rx="3.400" fill="#b51a20"/><path d="M8 3.600h8l1.500 3.400h-11z" fill="#b51a20"/><rect x="2" y="9.600" width="20" height="7.600" fill="#e2534f"/><circle cx="12" cy="13.300" r="5.200" fill="#fff3df"/><circle cx="12" cy="13.300" r="3.300" fill="#5b7f9c"/><circle cx="10.900" cy="12.100" r="1.100" fill="#fff"/><circle cx="18.700" cy="8.400" r="1" fill="#ffd84d"/>',
  trash: '<path d="M5 8h14l-1.100 11.500c-.1 1-.9 1.800-2 1.800H8.100c-1.100 0-1.900-.8-2-1.800z" fill="currentColor"/><rect x="3.500" y="4.600" width="17" height="2.900" rx="1.300" fill="currentColor"/><rect x="8.700" y="2.600" width="6.600" height="3" rx="1.200" fill="currentColor"/>',
  pause: '<rect x="5.200" y="4" width="5" height="16" rx="2.300" fill="var(--pick)"/><rect x="13.800" y="4" width="5" height="16" rx="2.300" fill="var(--pick)"/>',
  left: line('M14.800 4.800L7.600 12l7.200 7.200'),
  right: line('M9.200 4.800l7.200 7.200-7.200 7.200'),
  skip: line('M4.500 5.500l6.500 6.500-6.500 6.500M12.500 5.500l6.500 6.500-6.500 6.500'),
  play: '<path d="M7 4.500v15c0 .9 1 1.500 1.800 1l12-7.500c.7-.5.700-1.500 0-2L8.800 3.500C8 3 7 3.600 7 4.500z" fill="currentColor"/>',
  up: line('M4.800 15.200L12 8l7.200 7.200'),
  down: line('M4.800 8.800L12 16l7.200-7.200'),
  check: line('M5 12.500l4.500 4.500L19 7.500'),
  lock: '<path fill="currentColor" d="M7 10V8a5 5 0 0 1 10 0v2h1.500A1.500 1.500 0 0 1 20 11.500v8a1.500 1.500 0 0 1-1.500 1.500h-13A1.500 1.500 0 0 1 4 19.500v-8A1.500 1.500 0 0 1 5.500 10zm2.400 0h5.200V8a2.600 2.600 0 0 0-5.200 0z"/>',
  magnet: '<path fill="#d8232a" d="M3.500 4h5.600v8a2.900 2.900 0 0 0 5.800 0V4h5.600v8a8.500 8.500 0 0 1-17 0z"/><path fill="#efe6da" d="M3.500 3.300h5.600v4.200H3.500zM14.900 3.300h5.600v4.200h-5.600z"/>',
  bubble: '<circle cx="12" cy="12" r="9.800" fill="#5fa9d8"/><circle cx="12" cy="12" r="8" fill="#c6ecff"/><path d="M7.300 10.600A5.600 5.600 0 0 1 11 6.900" fill="none" stroke="#fff" stroke-width="2.400" stroke-linecap="round"/>',
  star: '<path d="M12 1.900c.6 0 1.100.3 1.400.9l2.300 4.900 5.300.7c1.300.2 1.800 1.700.9 2.600L18 14.700l1 5.300c.2 1.300-1.100 2.200-2.200 1.600L12 19l-4.800 2.600C6.100 22.200 4.800 21.300 5 20l1-5.300L2.100 11c-.9-.9-.4-2.400.9-2.600l5.300-.7 2.300-4.900c.3-.6.800-.9 1.400-.9z" fill="currentColor"/>',
  flag: '<rect x="4" y="2.500" width="2.800" height="19.500" rx="1.400" fill="#a4521c"/><path d="M6.800 3.800c4-1.800 7 1.800 13.200.2.600-.1 1 .3 1 .9v8.600c0 .5-.3.900-.8 1-5.900 1.500-9.400-1.900-13.400-.2z" fill="#d8232a"/><path d="M13.700 6l1 2 2.200.3-1.600 1.500.4 2.200-2-1-2 1 .4-2.200-1.600-1.500 2.200-.3z" fill="#ffe591"/>',
  double: '<circle cx="12" cy="12" r="10" fill="#7a4bd1"/><text x="12" y="16.600" text-anchor="middle" font-family="M PLUS Rounded 1c" font-weight="900" font-size="12.500" fill="#fff">×2</text>',
  fever: '<path d="M12 1.900c.6 0 1.100.3 1.400.9l2.300 4.900 5.300.7c1.300.2 1.800 1.700.9 2.600L18 14.700l1 5.300c.2 1.300-1.100 2.200-2.200 1.600L12 19l-4.800 2.600C6.100 22.200 4.800 21.300 5 20l1-5.300L2.100 11c-.9-.9-.4-2.400.9-2.600l5.300-.7 2.300-4.900c.3-.6.800-.9 1.400-.9z" fill="#f5b81f"/><path d="M12 4.600l2 4.600 4.700.6-3.500 3.300z" fill="#ffe591"/>',
};

export const icon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true">${PATHS[name]}</svg>`;

export function fillIcons(root = document) {
  for (const el of root.querySelectorAll('i[data-icon]')) if (!el.firstChild) el.innerHTML = icon(el.dataset.icon);
}
