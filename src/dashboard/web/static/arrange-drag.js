// Drag a card into place on Arrange Home and Arrange this page (decision 0227). It only adds to the buttons, which
// still work with the keyboard and with scripts off: a drop sends the same kind of form as Move earlier, and the
// page comes back from the program with the cards in their new order.
(function () {
  'use strict';
  const grid = document.querySelector('.cards.arranging');
  if (!grid) return;
  const cards = Array.from(grid.children).filter((c) => c.dataset.card && c.querySelector('form.arrange-tools'));
  if (cards.length < 2) return;
  let dragged = null;
  const clear = () => cards.forEach((c) => c.classList.remove('drop-before', 'drop-after'));
  // In a grid of several columns a drop on a card's right half puts the card after it; in one column, its lower half.
  const columns = () => getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length;
  const after = (card, event) => {
    const box = card.getBoundingClientRect();
    return columns() > 1 ? event.clientX > box.left + box.width / 2 : event.clientY > box.top + box.height / 2;
  };
  const send = (card, before) => {
    const tools = card.querySelector('form.arrange-tools');
    const form = document.createElement('form');
    form.method = 'post';
    form.action = tools.getAttribute('action');
    const add = (name, value) => {
      const input = document.createElement('input');
      input.type = 'hidden';
      input.name = name;
      input.value = value;
      form.appendChild(input);
    };
    tools.querySelectorAll('input[type="hidden"]').forEach((i) => add(i.name, i.value));
    add('do', 'place');
    add('before', before);
    document.body.appendChild(form);
    form.submit();
  };
  cards.forEach((card) => {
    card.draggable = true;
    // A link or picture inside a card would otherwise be dragged on its own (and dropping it opens it), so a drag
    // that starts on one moves the whole card instead.
    card.querySelectorAll('a, img').forEach((part) => { part.draggable = false; });
    card.addEventListener('dragstart', (event) => {
      dragged = card;
      card.classList.add('dragging');
      event.dataTransfer.effectAllowed = 'move';
      event.dataTransfer.setData('text/plain', card.dataset.card);
    });
    card.addEventListener('dragend', () => {
      card.classList.remove('dragging');
      clear();
      dragged = null;
    });
    card.addEventListener('dragover', (event) => {
      if (!dragged || dragged === card) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = 'move';
      clear();
      card.classList.add(after(card, event) ? 'drop-after' : 'drop-before');
    });
    card.addEventListener('drop', (event) => {
      if (!dragged || dragged === card) return;
      event.preventDefault();
      const next = after(card, event) ? cards[cards.indexOf(card) + 1] : card;
      const moving = dragged;
      clear();
      if (next === moving) return;  // dropped where it already is
      send(moving, next ? next.dataset.card : '');
    });
  });
}());
