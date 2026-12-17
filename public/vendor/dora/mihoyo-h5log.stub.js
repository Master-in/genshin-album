/* Local no-op replacement for the miHoYo h5log analytics SDK. */
(function (global) {
  if (global.miHoYoH5log) return;
  function logger() {
    return {
      setCommonInfo: function () {},
      error: function () {},
      warn: function () {},
      info: function () {},
      log: function () {},
      track: function () {},
      send: function () {}
    };
  }
  global.miHoYoH5log = { create: logger, version: "local-stub" };
})(typeof window !== "undefined" ? window : this);
