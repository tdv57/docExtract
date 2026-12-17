import { useState, type KeyboardEvent, type PointerEvent } from 'react';

type ResizableWidthOptionsT = {
  initialWidth: number;
  minWidth: number;
  maxWidthRatio: number;
  keyboardStep: number;
};

export function useResizableWidth({
  initialWidth,
  minWidth,
  maxWidthRatio,
  keyboardStep,
}: ResizableWidthOptionsT) {
  const [width, setWidth] = useState(initialWidth);
  const [isResizing, setIsResizing] = useState(false);

  const maxWidth = Math.max(minWidth, Math.round(window.innerWidth * maxWidthRatio));
  const clamp = (value: number) => Math.min(Math.max(value, minWidth), maxWidth);

  const onPointerDown = (event: PointerEvent<HTMLElement>) => {
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    setIsResizing(true);
  };

  const onPointerMove = (event: PointerEvent<HTMLElement>) => {
    if (!isResizing) return;
    setWidth(clamp(window.innerWidth - event.clientX));
  };

  const onLostPointerCapture = () => {
    setIsResizing(false);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLElement>) => {
    if (event.key === 'ArrowLeft') setWidth(clamp(width + keyboardStep));
    if (event.key === 'ArrowRight') setWidth(clamp(width - keyboardStep));
  };

  return {
    width: clamp(width),
    minWidth,
    maxWidth,
    isResizing,
    handleProps: { onPointerDown, onPointerMove, onLostPointerCapture, onKeyDown },
  };
}
