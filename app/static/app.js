/** Minimal vanilla JS for Project Control Center */

function copyPath(path) {
  navigator.clipboard.writeText(path).then(function () {
    alert('Path copied to clipboard');
  });
}

document.addEventListener('DOMContentLoaded', function () {
  // Auto-expand file tree filter on mobile
  var treeFilter = document.querySelector('.filter-bar input[name="q"]');
  if (treeFilter) {
    treeFilter.addEventListener('input', function () {
      // debounce handled by form submit button
    });
  }
});
