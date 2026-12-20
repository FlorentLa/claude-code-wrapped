// Shrinks what does not fit: a long total to its column, then the whole slide to its frame.
function fit(section) {
  const style = element => section.ownerDocument.defaultView.getComputedStyle(element);
  const frame = section.querySelector(".frame");
  const page = frame.firstElementChild;
  page.style.transform = "";
  // Unusually long totals still belong to the column their label identifies.
  for (const value of page.querySelectorAll(".stats dd, .token-total")) {
    value.style.fontSize = "";
    if (value.scrollWidth > value.clientWidth && value.clientWidth) {
      value.style.fontSize = parseFloat(style(value).fontSize) * value.clientWidth / value.scrollWidth * .98 + "px";
    }
  }
  const room = frame.clientHeight - parseFloat(style(frame).paddingTop) - parseFloat(style(frame).paddingBottom);
  const scale = Math.min(1, room / page.offsetHeight);
  if (scale < 1) page.style.transform = "scale(" + Math.max(.01, scale) + ")";
}

// Hands a file made in the page to the browser's downloads, named after the year of the page.
function save(file, extension) {
  const href = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = href;
  link.download = "claude-code-wrapped-" + document.querySelector(".edition").textContent.split(" ")[0] + "." + extension;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(href), 8000);
}
