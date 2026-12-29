let activePicker;
const svg = (path, className) => {
  const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  icon.setAttribute('viewBox', '0 0 20 20');
  icon.setAttribute('fill', 'none');
  icon.setAttribute('aria-hidden', 'true');
  icon.classList.add(className);
  const line = document.createElementNS(icon.namespaceURI, 'path');
  line.setAttribute('d', path);
  line.setAttribute('stroke', 'currentColor');
  line.setAttribute('stroke-width', '1.75');
  line.setAttribute('stroke-linecap', 'round');
  line.setAttribute('stroke-linejoin', 'round');
  icon.append(line);
  return icon;
};

document.addEventListener('pointerdown', (event) => {
  if (
    activePicker &&
    !activePicker.element.contains(event.target) &&
    !activePicker.popup.contains(event.target)
  )
    activePicker.commitCurrent();
});
document.addEventListener('focusin', (event) => {
  if (
    activePicker &&
    !activePicker.element.contains(event.target) &&
    !activePicker.popup.contains(event.target)
  )
    activePicker.commitCurrent();
});
window.addEventListener('resize', () => activePicker?.position());
window.addEventListener(
  'scroll',
  (event) => {
    if (activePicker && !activePicker.popup.contains(event.target)) activePicker.position();
  },
  true,
);

export function createPicker({
  id,
  labelId,
  name,
  options = [],
  value,
  describedBy,
  required = false,
  onChange,
}) {
  const element = document.createElement('div');
  element.className = 'picker';
  const trigger = document.createElement('button');
  trigger.type = 'button';
  trigger.id = id;
  trigger.className = 'picker-trigger';
  trigger.setAttribute('role', 'combobox');
  trigger.setAttribute('aria-haspopup', 'listbox');
  trigger.setAttribute('aria-expanded', 'false');
  trigger.setAttribute('aria-controls', id + '-options');
  trigger.setAttribute('aria-labelledby', labelId);
  if (required) trigger.setAttribute('aria-required', 'true');
  if (describedBy) trigger.setAttribute('aria-describedby', describedBy);
  const text = document.createElement('span');
  text.className = 'picker-value';
  trigger.append(text, svg('m5 7.5 5 5 5-5', 'picker-chevron'));
  const backing = document.createElement('input');
  backing.type = 'hidden';
  if (name) backing.name = name;
  element.append(trigger, backing);
  const popup = document.createElement('div');
  popup.id = id + '-options';
  popup.className = 'picker-menu';
  popup.role = 'listbox';
  popup.setAttribute('aria-labelledby', labelId);
  popup.hidden = true;
  document.body.append(popup);
  let choices = [],
    selected = '',
    highlighted = 0,
    typed = '',
    typedAt = 0;

  function highlight(index) {
    highlighted = Math.max(0, Math.min(index, choices.length - 1));
    [...popup.children].forEach((option, i) => option.classList.toggle('highlighted', i === highlighted));
    const option = popup.children[highlighted];
    if (option) {
      trigger.setAttribute('aria-activedescendant', option.id);
      if (option.offsetTop < popup.scrollTop) popup.scrollTop = option.offsetTop;
      else if (option.offsetTop + option.offsetHeight > popup.scrollTop + popup.clientHeight)
        popup.scrollTop = option.offsetTop + option.offsetHeight - popup.clientHeight;
    }
  }
  function close() {
    popup.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
    trigger.removeAttribute('aria-activedescendant');
    typed = '';
    if (activePicker === api) activePicker = undefined;
  }
  function position() {
    const rect = trigger.getBoundingClientRect();
    if (rect.bottom < 0 || rect.top > window.innerHeight) {
      close();
      return;
    }
    const width = Math.min(Math.max(rect.width, 260), window.innerWidth - 24);
    const below = window.innerHeight - rect.bottom - 14,
      above = rect.top - 14;
    const useBelow = below >= 180 || below >= above;
    const available = Math.max(80, useBelow ? below : above);
    popup.style.width = width + 'px';
    popup.style.maxHeight = Math.min(320, available) + 'px';
    popup.style.left = Math.max(12, Math.min(rect.left, window.innerWidth - width - 12)) + 'px';
    popup.style.top = '';
    popup.style.bottom = '';
    if (useBelow) popup.style.top = rect.bottom + 6 + 'px';
    else popup.style.bottom = window.innerHeight - rect.top + 6 + 'px';
  }
  function open(index) {
    if (!choices.length || trigger.disabled) return;
    activePicker?.close();
    position();
    popup.hidden = false;
    trigger.setAttribute('aria-expanded', 'true');
    activePicker = api;
    highlight(
      index ??
        Math.max(
          0,
          choices.findIndex(([v]) => String(v) === selected),
        ),
    );
  }
  function setValue(value) {
    const choice = choices.find(([v]) => String(v) === String(value)) ?? choices[0];
    selected = choice ? String(choice[0]) : '';
    backing.value = selected;
    trigger.value = selected;
    text.textContent = choice?.[1] ?? 'Choose an option';
    [...popup.children].forEach((option, i) =>
      option.setAttribute('aria-selected', String(String(choices[i][0]) === selected)),
    );
  }
  function commit(index, restoreFocus = true) {
    const next = choices[index];
    if (!next) return;
    const changed = String(next[0]) !== selected;
    setValue(next[0]);
    close();
    if (restoreFocus) trigger.focus({ preventScroll: true });
    if (changed) onChange?.(next[0]);
  }
  function setOptions(next, nextValue) {
    close();
    choices = next;
    popup.replaceChildren(
      ...choices.map(([v, label], index) => {
        const option = document.createElement('div');
        option.id = id + '-option-' + index;
        option.className = 'picker-option';
        option.role = 'option';
        option.dataset.value = v;
        const name = document.createElement('span');
        name.textContent = label;
        option.append(name, svg('m4.5 10 3.5 3.5 7.5-7.5', 'picker-check'));
        option.addEventListener('pointerdown', (event) => event.preventDefault());
        option.addEventListener('pointermove', () => highlight(index));
        option.addEventListener('click', () => commit(index));
        return option;
      }),
    );
    setValue(nextValue ?? selected);
  }
  trigger.addEventListener('click', () => (popup.hidden ? open() : close()));
  trigger.addEventListener('keydown', (event) => {
    const isOpen = !popup.hidden;
    if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
      event.preventDefault();
      const index =
        event.key === 'Home'
          ? 0
          : event.key === 'End'
            ? choices.length - 1
            : isOpen
              ? highlighted + (event.key === 'ArrowDown' ? 1 : -1)
              : undefined;
      if (!isOpen) open(index);
      else highlight(index);
    } else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      if (isOpen) commit(highlighted);
      else open();
    } else if (event.key === 'Escape' && isOpen) {
      event.preventDefault();
      event.stopPropagation();
      close();
    } else if (event.key === 'Tab' && isOpen) commit(highlighted, false);
    else if (event.key.length === 1 && !event.altKey && !event.ctrlKey && !event.metaKey) {
      event.preventDefault();
      const now = Date.now();
      typed = now - typedAt > 650 ? event.key.toLowerCase() : typed + event.key.toLowerCase();
      typedAt = now;
      if (!isOpen) open();
      const index = choices.findIndex(([, label]) => label.toLowerCase().startsWith(typed));
      if (index >= 0) highlight(index);
    }
  });
  const api = {
    element,
    popup,
    trigger,
    setValue,
    setOptions,
    close,
    position,
    commitCurrent() {
      commit(highlighted, false);
    },
    destroy() {
      close();
      popup.remove();
    },
  };
  setOptions(options, value);
  return api;
}
