/** Keep the whole popup above the 46 px pin, with room for its pointer. */
export function popupPlacement(pin: { x: number; y: number },
  popup: { width: number; height: number }, viewport: { width: number; height: number }) {
  const available = pin.y - 54 - 8;
  if (available < 90) return null;
  const maxHeight = Math.min(350, available);
  const height = Math.min(popup.height, maxHeight);
  const left = Math.max(8, Math.min(viewport.width - popup.width - 8, pin.x - popup.width / 2));
  return { left, top: pin.y - 54 - height, height, maxHeight,
    tipX: Math.max(14, Math.min(popup.width - 14, pin.x - left)) };
}
