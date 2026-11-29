// EXAMPLE PACK — copy this shape. Not loaded by the app; check with: node tools/check.mjs zro-pack-example.js
// Stage is 200x200. Zro stands at x≈99, feet on y≈184, head centre (99,76) r17, shoulders (78,102)/(120,102).
// Keep everything inside x 6..194, y 2..194. Draw props with ZRO.h helpers; only constant strings in text.
(() => {
  const { INK, PAPER, GOLD, RED, path, circle, rect, text, sparkle, star, heart, bubble, motion } = ZRO.h;

  // 1) Thumbs up: arm pumps up/down, sparkle pops on the top frame.
  ZRO.define('example-thumbs', {
    label: 'Thumbs up', cat: 'example', fps: 8, still: 2,
    frames: () => [0, 1, 2, 2, 1, 0].map((k, i) => {
      const hand = [146, 98 - k * 8];
      return {
        dy: k === 2 ? -1 : 0, mouthShape: 'smile', mouth: 2,
        R: [[120, 102], [142, 112], hand],
        // the thumb sticks up out of the hand circle
        over: path(`M${hand[0]} ${hand[1] - 5} v-9`, { w: 5 }) + path(`M${hand[0]} ${hand[1] - 5} v-9`, { w: 2, stroke: PAPER }),
        top: k === 2 ? sparkle(162, 72, 5) + sparkle(150, 60, 3) : '',
      };
    }),
  });

  // 2) Shades-off double take: uses eyes/brows/shades fields and a jump (lift).
  ZRO.define('example-double-take', {
    label: 'Double take', cat: 'example', fps: 7, still: 4,
    frames: () => [
      { shades: 'on' }, { shades: 'low', eyes: 'open', tilt: 4 }, { shades: 'low', eyes: 'wide', brows: 'up', tilt: 6, lift: 6 },
      { shades: 'up', eyes: 'wide', brows: 'up', mouth: 6, lift: 10, top: text(150, 50, '!?', { size: 20 }) },
      { shades: 'up', eyes: 'wide', brows: 'up', mouth: 5, lift: 4, top: text(150, 52, '!?', { size: 18 }) },
      { shades: 'low', eyes: 'open', tilt: 2 },
    ],
  });
})();
