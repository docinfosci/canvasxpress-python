/*
 * CanvasXpress NiceGUI component
 *
 * The Vue component behind canvasxpress.render.nicegui.CXNiceGUIElement. It
 * draws one CanvasXpress chart in the NiceGUI page's own DOM, so every chart
 * on the page shares one copy of the CanvasXpress library and charts can
 * broadcast to each other. NiceGUI loads it as an ES module, which is why it
 * uses import and export; it is otherwise plain JavaScript that needs no build
 * step. NiceGUI uses the file name as a JavaScript identifier, so it is
 * written with an underscore rather than the hyphen of the other resources.
 *
 * The shared loader (window.canvasxpress.loadLibrary) and fill support
 * (window.canvasxpress.fillContainer) are the package's canvasxpress-loader.js
 * and canvasxpress-fill.js, which the element registers as NiceGUI libraries
 * under those names.
 *
 * The chart prop is {target_id, placeholder_id, canvas, js, js_url, css_url,
 * license_url, width, height, fill_to_width, fill_to_height}: the canvas
 * element and creation JavaScript are rendered with placeholder_id, which is
 * replaced with target_id, or with a unique variant of it if another chart on
 * the page already uses that ID.
 */
import "canvasxpress-loader";
import "canvasxpress-fill";

// Suffix counter for charts whose ID is already in use on the page.
var duplicateCount = 0;

function destroyChart(targetId) {
  if (!targetId || !window.CanvasXpress) {
    return;
  }
  try {
    var chart = window.CanvasXpress.getObject(targetId);
    if (chart) {
      chart.destroy();
    }
  } catch (error) {
    console.error("Chart " + targetId + " could not be destroyed:", error);
  }
}

export default {
  template: '<div class="canvasxpress-nicegui"></div>',
  props: {
    chart: Object,
  },
  mounted: function () {
    this.draw();
  },
  watch: {
    chart: {
      handler: function () {
        this.draw();
      },
      deep: true,
    },
  },
  beforeUnmount: function () {
    this.clear();
  },
  methods: {
    clear: function () {
      if (this.stopFill) {
        this.stopFill();
        this.stopFill = null;
      }
      destroyChart(this.targetId);
      this.targetId = null;
    },
    draw: function () {
      var self = this;
      var data = this.chart;
      var root = this.$el;
      if (!data || !root) {
        return;
      }

      // Each draw replaces the previous chart of this element.
      this.run = (this.run || 0) + 1;
      var run = this.run;
      this.clear();

      // Charts share the page's DOM, so give a chart a unique ID if another
      // chart already uses its render_to ID.
      var targetId = data.target_id;
      var existing = document.getElementById(targetId);
      if (existing && !root.contains(existing)) {
        duplicateCount += 1;
        targetId = targetId + "_" + duplicateCount;
      }
      this.targetId = targetId;
      var chartJs = data.js.split(data.placeholder_id).join(targetId);

      root.innerHTML = data.canvas.split(data.placeholder_id).join(targetId);

      window.canvasxpress
        .loadLibrary({
          jsUrl: data.js_url,
          cssUrl: data.css_url,
          licenseUrl: data.license_url,
        })
        .then(
          function () {
            // Skip if a newer draw replaced this chart while the library loaded.
            if (self.run !== run) {
              return;
            }
            // As with a script tag, a chart script error is logged and leaves
            // the chart's DOM in place for CanvasXpress.
            try {
              new Function(chartJs)();
            } catch (error) {
              console.error("CanvasXpress chart " + targetId + " failed:", error);
            }
            if (data.fill_to_width || data.fill_to_height) {
              self.stopFill = window.canvasxpress.fillContainer(root, targetId, {
                fillToWidth: data.fill_to_width,
                fillToHeight: data.fill_to_height,
                width: data.width,
                height: data.height,
              });
            }
          },
          function (error) {
            console.error(error);
            root.textContent = "CanvasXpress could not be loaded: " + error.message;
          }
        );
    },
  },
};
