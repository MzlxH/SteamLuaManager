const fs = require('fs');
let s = fs.readFileSync('src/main.jsx', 'utf8');
const comp = `function LogoArt({ appid, alt = "", className = "", onFail }) {
  const [src, setSrc] = useState(null);
  useEffect(() => {
    let alive = true;
    setSrc(null);
    const img = new Image();
    img.onload = () => {
      if (!alive) return;
      try {
        const c = document.createElement("canvas");
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        const ctx = c.getContext("2d");
        ctx.drawImage(img, 0, 0);
        const data = ctx.getImageData(0, 0, c.width, c.height).data;
        let minX = c.width, minY = c.height, maxX = -1, maxY = -1;
        for (let y = 0; y < c.height; y++) {
          for (let x = 0; x < c.width; x++) {
            if (data[(y * c.width + x) * 4 + 3] > 8) {
              if (x < minX) minX = x;
              if (x > maxX) maxX = x;
              if (y < minY) minY = y;
              if (y > maxY) maxY = y;
            }
          }
        }
        if (maxX < minX || maxY < minY) { onFail && onFail(); return; }
        const pad = 2;
        minX = Math.max(0, minX - pad); minY = Math.max(0, minY - pad);
        maxX = Math.min(c.width - 1, maxX + pad); maxY = Math.min(c.height - 1, maxY + pad);
        const out = document.createElement("canvas");
        out.width = maxX - minX + 1; out.height = maxY - minY + 1;
        out.getContext("2d").drawImage(c, minX, minY, out.width, out.height, 0, 0, out.width, out.height);
        setSrc(out.toDataURL("image/png"));
      } catch (e) { onFail && onFail(); }
    };
    img.onerror = () => { if (alive) onFail && onFail(); };
    img.src = "/api/art/" + appid + "/logo";
    return () => { alive = false; };
  }, [appid]);
  if (!src) return null;
  return <img className={className} src={src} alt={alt} />;
}

function StatusPill`;
s = s.replace('function StatusPill', comp);
s = s.replace(`{heroLogoOk ? (
                      <img className="vl-hero-logo" src={\`/api/art/\${hero.appid}/logo\`} alt={hero.name} onError={() => setHeroLogoOk(false)} />
                    ) : (
                      <h1>{hero.name}</h1>
                    )}`, `{heroLogoOk ? (
                      <LogoArt appid={hero.appid} alt={hero.name} className="vl-hero-logo" onFail={() => setHeroLogoOk(false)} />
                    ) : null}
                    {!heroLogoOk && <h1>{hero.name}</h1>}`);
fs.writeFileSync('src/main.jsx', s);
console.log('main patched', s.includes('function LogoArt'));
let html = fs.readFileSync('index.html', 'utf8');
if (!html.includes('rel="icon"')) {
  html = html.replace('<title>SteamLuaManager</title>', '<title>SteamLuaManager</title>\n<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 32 32\'%3E%3Cdefs%3E%3ClinearGradient id=\'g\' x1=\'0\' y1=\'0\' x2=\'1\' y2=\'1\'%3E%3Cstop stop-color=\'%238b5cf6\'/%3E%3Cstop offset=\'1\' stop-color=\'%23ec4899\'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width=\'32\' height=\'32\' rx=\'9\' fill=\'url(%23g)\'/%3E%3Ctext x=\'16\' y=\'21\' font-size=\'13\' font-weight=\'800\' text-anchor=\'middle\' fill=\'white\' font-family=\'Segoe UI,sans-serif\'%3ESL%3C/text%3E%3C/svg%3E">');
  fs.writeFileSync('index.html', html);
  console.log('favicon added');
}
