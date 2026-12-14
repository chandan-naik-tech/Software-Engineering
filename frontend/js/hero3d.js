/**
 * Three.js 3D Hero Scene:
 * - Procedural 3D Hardcover Books (Mocha Brown covers, Champagne Gold spines, Burnt Amber ribbons)
 * - Faceted Origami Polyhedra & Low-Density Champagne Particle Field
 * - 3D Extruded "Software Engineering" TextGeometry (with accessible CSS 3D fallback)
 * - Performance guards: lazy init, pixel ratio cap <= 2, visibilitychange pause, IntersectionObserver pause,
 *   reduced-motion & low-end device fallback.
 */

(function setupHero3D() {
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isLowEndDevice = (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2) || window.innerWidth < 640;

  function readCssColor(varName, fallback) {
    const val = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
    return val || fallback;
  }

  function initPointerParallaxFallback() {
    const titleEl = document.getElementById('hero-title-3d');
    const heroEl = document.getElementById('hero-section');
    const heroBook = document.querySelector('#hero-css-book-fallback .book3d');

    if (heroEl && !prefersReducedMotion) {
      heroEl.addEventListener('pointermove', (e) => {
        const nx = (e.clientX / window.innerWidth) - 0.5;
        const ny = (e.clientY / window.innerHeight) - 0.5;
        if (titleEl) {
          titleEl.style.transform = `perspective(1000px) rotateX(${ny * -8}deg) rotateY(${nx * 10}deg)`;
        }
        if (heroBook) {
          heroBook.style.transform = `rotateY(${-20 + nx * 36}deg) rotateX(${8 - ny * 26}deg)`;
        }
      });
      heroEl.addEventListener('pointerleave', () => {
        if (titleEl) titleEl.style.transform = '';
        if (heroBook) heroBook.style.transform = '';
      });
    }

    // Interactive direct tilt for every 3D book scene on the page (Hero + About Compendium)
    if (!prefersReducedMotion) {
      document.querySelectorAll('.book3d-scene').forEach((sceneEl) => {
        const book = sceneEl.querySelector('.book3d');
        if (!book) return;
        sceneEl.addEventListener('pointermove', (e) => {
          const rect = sceneEl.getBoundingClientRect();
          const nx = ((e.clientX - rect.left) / rect.width) - 0.5;
          const ny = ((e.clientY - rect.top) / rect.height) - 0.5;
          book.style.transform = `rotateY(${-12 + nx * 46}deg) rotateX(${6 - ny * 32}deg) scale(1.04)`;
        });
        sceneEl.addEventListener('pointerleave', () => {
          book.style.transform = '';
        });
      });
    }
  }

  async function initThreeScene() {
    const canvas = document.getElementById('hero-canvas');
    const heroSection = document.getElementById('hero-section');
    if (!canvas || !heroSection || prefersReducedMotion || isLowEndDevice) return;

    // WebGL support check
    try {
      const testCtx = canvas.getContext('webgl2') || canvas.getContext('webgl');
      if (!testCtx) return;
    } catch {
      return;
    }

    let THREE;
    let FontLoader;
    let TextGeometry;
    try {
      THREE = await import('https://cdn.jsdelivr.net/npm/three@0.169.0/build/three.module.js');
      const flMod = await import('https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/loaders/FontLoader.js');
      const tgMod = await import('https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/geometries/TextGeometry.js');
      FontLoader = flMod.FontLoader;
      TextGeometry = tgMod.TextGeometry;
    } catch {
      // CDN unavailable (e.g. offline): CSS 3D book & 3D text remain seamlessly visible
      return;
    }

    const goldHex = readCssColor('--primary-gold', '#F4D9A0');
    const amberHex = readCssColor('--accent', '#C8792C');
    const mochaHex = readCssColor('--mocha', '#5B4632');
    const pagesHex = readCssColor('--book-pages', '#EFE2CA');

    const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(heroSection.clientWidth, heroSection.clientHeight, false);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, heroSection.clientWidth / heroSection.clientHeight, 0.1, 100);
    camera.position.set(0, 0.4, 11.5);

    // Warm golden volumetric lighting matching reference aesthetic
    const ambient = new THREE.AmbientLight(goldHex, 0.65);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(goldHex, 2.2);
    keyLight.position.set(7, 8, 6);
    scene.add(keyLight);

    const rimLight = new THREE.PointLight(amberHex, 3.4, 24);
    rimLight.position.set(-5, -2, 5);
    scene.add(rimLight);

    // Materials
    const coverMat = new THREE.MeshStandardMaterial({ color: mochaHex, roughness: 0.48, metalness: 0.18 });
    const goldMat = new THREE.MeshStandardMaterial({ color: goldHex, roughness: 0.25, metalness: 0.85 });
    const amberMat = new THREE.MeshStandardMaterial({ color: amberHex, roughness: 0.32, metalness: 0.55 });
    const pagesMat = new THREE.MeshStandardMaterial({ color: pagesHex, roughness: 0.8, metalness: 0.02 });

    // Helper: Build a detailed 3D Hardcover Book
    function create3DBook(scale = 1, tiltZ = 0) {
      const book = new THREE.Group();
      const w = 1.65 * scale;
      const h = 2.25 * scale;
      const d = 0.34 * scale;

      const frontCover = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.05 * scale), coverMat);
      frontCover.position.z = d / 2;

      const backCover = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.05 * scale), coverMat);
      backCover.position.z = -d / 2;

      const spine = new THREE.Mesh(new THREE.BoxGeometry(0.08 * scale, h, d + 0.04 * scale), coverMat);
      spine.position.x = -w / 2;

      const pages = new THREE.Mesh(new THREE.BoxGeometry(w * 0.93, h * 0.94, d * 0.84), pagesMat);
      pages.position.x = 0.03 * scale;

      // Gold spine bands & cover medallion
      for (const yOff of [-0.72, 0, 0.72]) {
        const band = new THREE.Mesh(new THREE.BoxGeometry(0.1 * scale, 0.06 * scale, d + 0.06 * scale), goldMat);
        band.position.set(-w / 2, yOff * scale, 0);
        book.add(band);
      }
      const clasp = new THREE.Mesh(new THREE.BoxGeometry(w * 0.55, 0.06 * scale, 0.06 * scale), goldMat);
      clasp.position.set(0.06 * scale, 0.35 * scale, d / 2 + 0.02 * scale);

      // Burnt Amber Ribbon Bookmark
      const ribbon = new THREE.Mesh(new THREE.BoxGeometry(0.11 * scale, 0.55 * scale, 0.02 * scale), amberMat);
      ribbon.position.set(w * 0.22, -h / 2 - 0.18 * scale, 0.01 * scale);
      ribbon.rotation.z = 0.08;

      book.add(frontCover, backCover, spine, pages, clasp, ribbon);
      book.rotation.z = tiltZ;
      return book;
    }

    const cluster = new THREE.Group();
    cluster.position.set(2.55, -0.15, 0);

    const mainBook = create3DBook(1.12, -0.16);
    mainBook.position.set(0, 0.25, 0.4);
    mainBook.rotation.set(0.18, -0.45, -0.14);

    const upperBook = create3DBook(0.76, 0.22);
    upperBook.position.set(-1.55, 1.55, -0.9);
    upperBook.rotation.set(0.32, 0.42, 0.22);

    const lowerBook = create3DBook(0.68, -0.32);
    lowerBook.position.set(1.55, -1.35, -0.7);
    lowerBook.rotation.set(-0.22, -0.58, -0.25);

    // Origami Faceted Polyhedra (inspired by sculptural geometric planes)
    const crystal1 = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.55, 0),
      new THREE.MeshStandardMaterial({ color: goldHex, roughness: 0.22, metalness: 0.78, flatShading: true })
    );
    crystal1.position.set(1.9, 1.75, -0.4);

    const crystal2 = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.42, 0),
      new THREE.MeshStandardMaterial({ color: amberHex, roughness: 0.28, metalness: 0.65, flatShading: true })
    );
    crystal2.position.set(-1.6, -1.5, 0.35);

    cluster.add(mainBook, upperBook, lowerBook, crystal1, crystal2);
    scene.add(cluster);

    // Optional 3D Extruded "BCS501 · SE" / "Software Engineering" TextGeometry floating subtly behind
    let textMesh = null;
    try {
      const loader = new FontLoader();
      loader.load(
        'https://cdn.jsdelivr.net/npm/three@0.169.0/examples/fonts/helvetiker_bold.typeface.json',
        (font) => {
          const geo = new TextGeometry('BCS501 · SE', {
            font,
            size: 0.52,
            depth: 0.14,
            curveSegments: 6,
            bevelEnabled: true,
            bevelThickness: 0.025,
            bevelSize: 0.02,
            bevelSegments: 3,
          });
          geo.center();
          textMesh = new THREE.Mesh(geo, [goldMat, amberMat]);
          textMesh.position.set(2.55, -2.25, 0.3);
          textMesh.rotation.y = -0.25;
          scene.add(textMesh);
        }
      );
    } catch {
      // non-fatal
    }

    // Low-density floating Champagne Gold particle dust
    const particleCount = 110;
    const positions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 16;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 10;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 6;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const pMat = new THREE.PointsMaterial({ color: goldHex, size: 0.055, transparent: true, opacity: 0.65 });
    const particles = new THREE.Points(pGeo, pMat);
    scene.add(particles);

    // Hide CSS fallback book once WebGL 3D scene is ready
    const cssBookStage = document.getElementById('hero-css-book-fallback');
    if (cssBookStage) {
      cssBookStage.style.opacity = '0';
      cssBookStage.style.pointerEvents = 'none';
    }

    // Mouse parallax & scroll state
    let targetX = 0;
    let targetY = 0;
    let scrollFactor = 0;
    let isRunning = true;
    let isVisible = true;
    let rafId = null;

    heroSection.addEventListener('pointermove', (e) => {
      targetX = ((e.clientX / window.innerWidth) - 0.5) * 0.9;
      targetY = ((e.clientY / window.innerHeight) - 0.5) * 0.6;
    });

    window.addEventListener('scroll', () => {
      scrollFactor = Math.min(window.scrollY / window.innerHeight, 1.2);
    }, { passive: true });

    window.addEventListener('resize', () => {
      if (!heroSection.clientWidth || !heroSection.clientHeight) return;
      camera.aspect = heroSection.clientWidth / heroSection.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(heroSection.clientWidth, heroSection.clientHeight, false);
    });

    // Responsive placement on smaller screens
    function adjustLayout() {
      if (window.innerWidth < 980) {
        cluster.position.set(0, -1.6, -1.2);
        cluster.scale.setScalar(0.75);
      } else {
        cluster.position.set(2.55, -0.1, 0);
        cluster.scale.setScalar(1);
      }
    }
    adjustLayout();
    window.addEventListener('resize', adjustLayout);

    // Pause when tab hidden or hero scrolled out of view
    document.addEventListener('visibilitychange', () => {
      isRunning = !document.hidden;
      if (isRunning && isVisible && !rafId) animate();
    });

    const observer = new IntersectionObserver(
      (entries) => {
        isVisible = entries[0].isIntersecting;
        if (isRunning && isVisible && !rafId) animate();
      },
      { threshold: 0.05 }
    );
    observer.observe(heroSection);

    // Smooth camera settle intro
    camera.position.z = 13.8;
    const clock = new THREE.Clock();

    function animate() {
      if (!isRunning || !isVisible) {
        rafId = null;
        return;
      }
      rafId = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      camera.position.z += (11.5 - camera.position.z) * 0.04;
      camera.position.x += (targetX * 0.9 - camera.position.x) * 0.05;
      camera.position.y += (-targetY * 0.65 + 0.4 - scrollFactor * 1.1 - camera.position.y) * 0.05;
      camera.lookAt(0.5, -0.1, 0);

      mainBook.position.y = 0.25 + Math.sin(t * 1.1) * 0.14;
      mainBook.rotation.y = -0.45 + Math.sin(t * 0.45) * 0.14 + targetX * 0.25;

      upperBook.position.y = 1.55 + Math.cos(t * 0.95) * 0.15;
      upperBook.rotation.y = 0.42 + t * 0.18;

      lowerBook.position.y = -1.35 + Math.sin(t * 1.25) * 0.12;
      lowerBook.rotation.y = -0.58 - t * 0.16;

      crystal1.rotation.x = t * 0.35;
      crystal1.rotation.y = t * 0.45;
      crystal2.rotation.x = -t * 0.4;
      crystal2.rotation.z = t * 0.3;

      if (textMesh) {
        textMesh.position.y = -2.25 + Math.sin(t * 0.9) * 0.08;
        textMesh.rotation.y = -0.25 + targetX * 0.2;
      }

      particles.rotation.y = t * 0.025;
      renderer.render(scene, camera);
    }

    animate();
  }

  document.addEventListener('DOMContentLoaded', () => {
    initPointerParallaxFallback();
    if ('requestIdleCallback' in window) {
      requestIdleCallback(() => initThreeScene(), { timeout: 1200 });
    } else {
      setTimeout(initThreeScene, 180);
    }
  });
})();
