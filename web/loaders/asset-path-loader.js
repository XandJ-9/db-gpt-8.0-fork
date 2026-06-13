/**
 * Custom webpack loader that prepends BASE_PATH to hardcoded static asset paths.
 * This ensures all image/icon paths work correctly when the app is served under a sub-path.
 */
module.exports = function (source) {
  const basePath = process.env.BASE_PATH || '';
  if (!basePath) return source;

  const ext = '(?:png|jpg|jpeg|gif|svg|apng|ico|webp)';

  // 1. Paths under known static directories: /icons/xxx.png, /pictures/xxx.svg, etc.
  const staticDirs = ['icons', 'pictures', 'models', 'images', 'agents'];
  source = source.replace(
    new RegExp(`(['"\`])(/(?:${staticDirs.join('|')})/[^'"\`]*\\.${ext})(['"\`])`, 'g'),
    (_, q, path, endQ) => `${q}${basePath}${path}${endQ}`,
  );

  // 2. Root-level static files (no directory prefix, just filename.xxx)
  //    Matches '/logo_zh_latest.png', '/LOGO_SMALL.png', '/empty.png', '/favicon.ico' etc.
  source = source.replace(
    new RegExp(`(['"\`])/([a-zA-Z0-9_-]+\\.${ext})(['"\`])`, 'g'),
    (_, q, path, endQ) => `${q}${basePath}/${path}${endQ}`,
  );

  // 3. _next static worker paths (used by Monaco OB plugin)
  source = source.replace(
    /(['"`])(\/_next\/static\/ob-workers\/[^'"`]+\.js)(['"`])/g,
    (_, q, path, endQ) => `${q}${basePath}${path}${endQ}`,
  );

  // 4. _next/static/css/ paths from genAntdCss.ts (template literal, no leading /)
  source = source.replace(
    /(_next\/static\/css\/[a-zA-Z0-9_-]+\/antd\.min\.[a-f0-9]+\.css)/g,
    (match) => `${basePath}/${match}`,
  );

  return source;
};
