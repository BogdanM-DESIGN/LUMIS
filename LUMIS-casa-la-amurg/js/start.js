// Runs before the first paint: tells the stylesheet that scripts work. (A file, not inline, for the strict CSP.)
document.documentElement.classList.replace('no-js', 'js');
