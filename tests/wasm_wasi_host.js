// Reference host for Tok --target wasm-wasi modules
// (docs/WASM.md): runs the module under Node's
// wasi_snapshot_preview1 implementation.
//
//   node tests/wasm_wasi_host.js prog.wasm [program args...]
//
// The preopen "/" maps to $TOK_WASI_PREOPEN, else the
// current directory, so readfile/writefile paths in the
// program resolve there. argv[0] is the wasm path, as in
// tests/wasm_host.js. Extern fns still import from env and
// get the same demo hosts / zero stubs as wasm_host.js.
"use strict";
var fs = require("fs");
var WASI = require("node:wasi").WASI;

function runWasi(wasmPath, tokArgs) {
  var data = fs.readFileSync(wasmPath);
  var bytes = new Uint8Array(data.length);
  bytes.set(data);
  if (!WebAssembly.validate(bytes)) {
    process.stderr.write("wasm_wasi_host: invalid module\n");
    return 2;
  }
  var wasi = new WASI({
    version: "preview1",
    args: tokArgs,
    env: {},
    preopens: { "/": process.env.TOK_WASI_PREOPEN || "." },
    returnOnExit: true
  });
  var module = new WebAssembly.Module(bytes);
  var env = {
    host_add: function (a, b) { return a + b; },
    host_neg: function (a) { return -a; },
    host_scale: function (x, k) { return x * Number(k); }
  };
  WebAssembly.Module.imports(module).forEach(function (im) {
    if (im.module === "env" && !(im.name in env)) {
      env[im.name] = function () { return 0n; };
    }
  });
  var instance = new WebAssembly.Instance(module, {
    wasi_snapshot_preview1: wasi.wasiImport,
    env: env
  });
  try {
    return wasi.start(instance);
  } catch (e) {
    // trap: the module already wrote its trap message
    if (process.env.TOK_WASM_DEBUG) {
      process.stderr.write("wasm_wasi_host trap: " +
        (e && e.message) + "\n");
    }
    return 1;
  }
}

if (typeof module !== "undefined" && require.main === module) {
  var wasmPath = process.argv[2];
  if (!wasmPath) {
    process.stderr.write(
      "usage: wasm_wasi_host.js prog.wasm [args...]\n");
    process.exitCode = 2;
  } else {
    process.exitCode = runWasi(wasmPath,
      [wasmPath].concat(process.argv.slice(3)));
  }
}
if (typeof module !== "undefined") {
  module.exports = { runWasi: runWasi };
}
