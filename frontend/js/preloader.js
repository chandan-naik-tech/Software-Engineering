/**
 * Synchronous pre-paint logo overlay initializer.
 * Runs immediately at the start of <body> so the logo covers the screen BEFORE
 * any new page section paints.
 */
(function mountPrePaintLogoOverlay() {
  const isNavTransition = sessionStorage.getItem('bcs501_nav_transition') === '1';
  const isFirstLaunch = !sessionStorage.getItem('bcs501_launched');

  if (!isNavTransition && !isFirstLaunch) return;

  const overlay = document.createElement('div');
  overlay.id = 'logo-splash-overlay';
  overlay.className = isNavTransition ? 'logo-splash-overlay quick active instant' : 'logo-splash-overlay active instant';
  overlay.setAttribute('aria-hidden', 'true');
  overlay.innerHTML = `
    <div class="logo-crest-wrap">
      <div class="logo-orbit"></div>
      <div class="logo-orbit-inner"></div>
      <img src="/assets/logo-crest.jpg" alt="BCS501 Software Engineering Logo" class="logo-crest-img" decoding="sync"/>
    </div>
    <div class="logo-splash-label">BCS501 &middot; Software Engineering</div>
  `;
  document.body.appendChild(overlay);
})();
