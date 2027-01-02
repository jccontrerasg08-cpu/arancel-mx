// Style: one square per fracción of the release, chapters in the order of the law, two tones that alternate by
// section. Hover names the chapter; a click opens it. The squares draw in once on load, never with reduced motion.
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import MOSAIC from './tariff-mosaic.json';

// The 22 sections of the LIGIE by their first and last chapter (77 is reserved, 98 holds special operations).
const SECTION_RANGES = [[1, 5], [6, 14], [15, 15], [16, 24], [25, 27], [28, 38], [39, 40], [41, 43], [44, 46], [47, 49], [50, 63], [64, 67], [68, 70], [71, 71], [72, 83], [84, 85], [86, 89], [90, 92], [93, 93], [94, 96], [97, 97], [98, 98]];
const sectionOf = (chapter) => SECTION_RANGES.findIndex(([from, to]) => Number(chapter) >= from && Number(chapter) <= to);
const CELLS = Object.entries(MOSAIC.counts).flatMap(([chapter, count]) => Array(count).fill(chapter));
const ODD = CELLS.map((chapter) => sectionOf(chapter) % 2 === 1);
const short = (text) => (text.length > 80 ? `${text.slice(0, text.lastIndexOf(' ', 78)).replace(/[;,]$/, '')}…` : text);

export function TariffMosaic({ copy, language }) {
  const canvas = useRef(null);
  const geometry = useRef(null);
  const redrawRef = useRef(() => {});
  const [hover, setHover] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    const element = canvas.current;
    const context = element.getContext('2d');
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let colors = {};
    let progress = reduce ? 1 : 0;
    let frame = 0;
    const readColors = () => {
      const style = getComputedStyle(document.documentElement);
      colors = Object.fromEntries(['a', 'b', 'hover'].map((key) => [key, style.getPropertyValue(`--mosaic-${key}`).trim()]));
    };
    const layout = () => {
      const ratio = devicePixelRatio || 1;
      const width = element.clientWidth;
      const height = element.clientHeight;
      element.width = width * ratio;
      element.height = height * ratio;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      let size = Math.max(3, Math.floor(Math.sqrt((width * height) / CELLS.length)));
      let columns = Math.floor(width / size);
      while (Math.ceil(CELLS.length / columns) * size > height && size > 3) { size -= 1; columns = Math.floor(width / size); }
      geometry.current = { size, columns, width, height, left: (width - columns * size) / 2, top: (height - Math.ceil(CELLS.length / columns) * size) / 2 };
    };
    // Paints cells [from, to) without clearing, so the entrance adds only the new squares on each frame.
    const paint = (from, to) => {
      const { size, columns, left, top } = geometry.current;
      const gap = size > 4 ? 1 : 0.5;
      const active = element.dataset.hover || null;
      for (let i = from; i < to; i += 1) {
        const chapter = CELLS[i];
        context.fillStyle = chapter === active ? colors.hover : ODD[i] ? colors.a : colors.b;
        context.fillRect(left + (i % columns) * size, top + Math.floor(i / columns) * size, size - gap, size - gap);
      }
    };
    let drawn = 0;
    const draw = () => {
      context.clearRect(0, 0, geometry.current.width, geometry.current.height);
      drawn = Math.floor(CELLS.length * (1 - (1 - progress) ** 3));
      paint(0, drawn);
    };
    const start = performance.now();
    const tick = (now) => {
      progress = Math.min(1, (now - start) / 1400);
      const next = Math.floor(CELLS.length * (1 - (1 - progress) ** 3));
      paint(drawn, next);
      drawn = next;
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    redrawRef.current = draw;
    readColors(); layout();
    if (reduce) draw(); else frame = requestAnimationFrame(tick);
    const redraw = () => { layout(); draw(); };
    const theme = new MutationObserver(() => { readColors(); draw(); });
    theme.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    addEventListener('resize', redraw);
    return () => { cancelAnimationFrame(frame); theme.disconnect(); removeEventListener('resize', redraw); };
  }, []);

  const chapterAt = (event) => {
    const { size, columns, left, top } = geometry.current || {};
    if (!size) return null;
    const box = canvas.current.getBoundingClientRect();
    const column = Math.floor((event.clientX - box.left - left) / size);
    const index = Math.floor((event.clientY - box.top - top) / size) * columns + column;
    return column >= 0 && column < columns && index >= 0 && index < CELLS.length ? CELLS[index] : null;
  };
  const onMove = (event) => {
    const chapter = chapterAt(event);
    if (chapter === hover) return;
    setHover(chapter);
    if (chapter) canvas.current.dataset.hover = chapter; else delete canvas.current.dataset.hover;
    redrawRef.current();
  };
  const onLeave = () => { setHover(null); delete canvas.current.dataset.hover; redrawRef.current(); };
  const onClick = (event) => { const chapter = chapterAt(event); if (chapter) navigate(`/app/record/${chapter}`); };
  const fracciones = (n) => `${n.toLocaleString('en-US')} ${language === 'en' ? 'tariff lines' : 'fracciones'}`;

  return <figure className="home-mosaic" aria-labelledby="home-mosaic-caption">
    <canvas ref={canvas} aria-hidden="true" onMouseMove={onMove} onMouseLeave={onLeave} onClick={onClick} style={{ cursor: hover ? 'pointer' : 'crosshair' }}/>
    <figcaption id="home-mosaic-caption" aria-live="polite">{hover
      ? <><b>{language === 'en' ? 'Chapter' : 'Capítulo'} {hover}</b>: <span lang="es-MX">{short(MOSAIC.names[hover] || '')}</span> <b>{fracciones(MOSAIC.counts[hover])}</b>.</>
      : `${copy.home.mosaicLabel.replace('{n}', MOSAIC.fracciones.toLocaleString('en-US'))} ${copy.home.mosaicHint}`}</figcaption>
    <p className="home-mosaic__more"><Link to="/chapters">{copy.home.mosaicMore}</Link></p>
  </figure>;
}
