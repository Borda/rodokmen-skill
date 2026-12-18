// Přepínač „jen roky / celá data“ ve sloupci Život (stránky Předci a Rod). Volba se pamatuje v prohlížeči
// (localStorage, když jde) a platí pro obě stránky.
const KEY = 'predci-zobrazeni';

export function initZivot(box: HTMLElement | null) {
  const buttons = document.querySelectorAll<HTMLButtonElement>('.view-switch button');
  const nastav = (v: string) => {
    if (!box) return;
    box.dataset.view = v;
    buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === v)));
    try { localStorage.setItem(KEY, v); } catch { /* úložiště zablokované */ }
  };
  let ulozeno = '';
  try { ulozeno = localStorage.getItem(KEY) || ''; } catch { /* úložiště zablokované */ }
  if (ulozeno === 'roky' || ulozeno === 'data') nastav(ulozeno);
  buttons.forEach((b) => b.addEventListener('click', () => nastav(b.dataset.view || 'roky')));
}
