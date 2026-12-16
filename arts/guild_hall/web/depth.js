const sum = box => box[0] + box[1] + box[2] + box[3];
const meet = (a, b) => a[0] - a[3] < b[2] - b[1] && b[0] - b[3] < a[2] - a[1];
const past = (a, b) => a[2] <= b[0] || a[3] <= b[1];

export function isBehind(a, b) {
  if (!meet(a, b)) return false;
  const back = past(a, b);
  return back === past(b, a) ? sum(a) < sum(b) : back;
}

export function sortByFloor(nodes) {
  const order = [];
  const seen = new Set();
  const visit = node => {
    if (seen.has(node)) return;
    seen.add(node);
    for (const other of nodes) if (isBehind(other.box, node.box)) visit(other);
    order.push(node);
  };
  nodes.forEach(visit);
  return order;
}
