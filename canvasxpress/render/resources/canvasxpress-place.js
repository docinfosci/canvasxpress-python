/*
 * window.canvasxpress.placeChart(id, token, create)
 *
 * Creates a chart built by canvasxpress-python's CXHtmlDocument in its own layout
 * cell, the element marked data-canvasxpress-render="<token>". It handles pages
 * that change after they load:
 *
 * - When another element already has the chart's ID, the chart is drawn under a
 *   unique ID instead of over the other element. That happens for charts with the
 *   same render_to in two notebook outputs, or a Shiny output with the same ID as
 *   its chart. Otherwise the chart keeps its own ID.
 * - When the cell was inserted by an htmx swap, the chart is created after htmx
 *   settles: during the swap htmx copies the attributes of the replaced canvas onto
 *   the new one and then restores them, which would wipe the drawing.
 * - Charts drawn under a unique ID are destroyed once their canvas leaves the page.
 *
 * create(target, cell) receives the element ID to draw under and the cell.
 */
(function () {
  var namespace = (window.canvasxpress = window.canvasxpress || {});
  if (namespace.placeChart) {
    return;
  }

  // Charts drawn under a unique ID, by that ID, with their canvas.
  var renamed = {};

  function releaseDetached() {
    Object.keys(renamed).forEach(function (target) {
      if (renamed[target].isConnected) {
        return;
      }
      delete renamed[target];
      try {
        var chart = CanvasXpress.getObject(target);
        if (chart) {
          chart.destroy();
        }
      } catch (error) {
        console.warn("CanvasXpress chart " + target + " could not be released:", error);
      }
    });
  }

  function placeChart(id, token, create) {
    var cell = document.querySelector('[data-canvasxpress-render="' + token + '"]');
    var done = false;

    function run() {
      if (done) {
        return;
      }
      done = true;
      releaseDetached();

      var target = id;
      var canvas = cell ? cell.querySelector("canvas") : null;
      if (canvas && document.querySelectorAll('[id="' + id + '"]').length > 1) {
        target = id + "_" + token;
        canvas.id = target;
        renamed[target] = canvas;
        console.warn(
          "Another element has the ID " + id + "; its chart is drawn as " + target + "."
        );
      }

      try {
        create(target, cell);
      } catch (error) {
        console.error("CanvasXpress chart " + id + " failed:", error);
      }
    }

    // htmx removes these classes once it has settled, after restoring the
    // attributes of the swapped-in elements. htmx-swapping is not one of them:
    // it marks the content being replaced, and an outerHTML swap can leave it
    // on the new element. The htmx:afterSettle event is not used either: after
    // an outerHTML swap it is sent from the replaced, detached element, so it
    // never reaches the document.
    var SWAPPING = ".htmx-settling, .htmx-added";
    var started = Date.now();

    function whenSettled() {
      if (cell && !cell.isConnected) {
        return; // Swapped out again before it settled.
      }
      if (cell && cell.closest(SWAPPING) && Date.now() - started < 2000) {
        setTimeout(whenSettled, 20);
        return;
      }
      run();
    }

    whenSettled();
  }

  namespace.placeChart = placeChart;
})();
