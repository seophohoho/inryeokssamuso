export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? '' : value);
  }
  node.append(...children.flat(2).filter(child => child != null && child !== false));
  return node;
}

export const button = (label, look, onclick, more = {}) => h('button', { type: 'button', class: look, onclick, ...more }, label);
export const icon = name => h('i', { class: name });
