// Reference host for Tok --target wasm modules (docs/WASM.md).
// Runs under Node and under the tok-js CLI (tok-wasm JIT /
// interpreter fallback) with identical observables.
//
//   node tests/wasm_host.js prog.wasm [program args...]
//   tok-js.elf tests/wasm_host.js prog.wasm [program args...]
//
// TOK_WASM_FORCE_FALLBACK=1 forces the tok-wasm interpreter
// (tok-js only; Node ignores it). TOK_WASM_STATS=1 prints
// tok-wasm stats to stderr after the run (tok-js only).
"use strict";
var fs = require("fs");

function makeHost(tokArgs) {
  var host = { memory: null, exitCode: null };
  var argBytes = tokArgs.map(function (a) {
    return new TextEncoder().encode(a);
  });
  function bytes(ptr, len) {
    return new Uint8Array(host.memory.buffer,
      Number(ptr), Number(len));
  }
  function text(ptr, len) {
    return new TextDecoder().decode(bytes(ptr, len));
  }
  host.env = {
    __tok_write: function (ptr, len, err) {
      var b = Buffer.from(bytes(ptr, len));
      if (Number(err)) process.stderr.write(b);
      else process.stdout.write(b);
    },
    __tok_exit: function (code) {
      var e = new Error("tok exit");
      e.tokExit = Number(code);
      throw e;
    },
    __tok_f64_parse: function (ptr, len) {
      return parseFloat(text(ptr, len).replace(/_/g, ""));
    },
    __tok_file_size: function (ptr, len) {
      try {
        var st = fs.statSync(text(ptr, len));
        if (!st.isFile() || st.size === 0) return -1n;
        return BigInt(st.size);
      } catch (e) { return -1n; }
    },
    __tok_read_file: function (ptr, len, dst, cap) {
      try {
        var data = fs.readFileSync(text(ptr, len));
        var n = Math.min(data.length, Number(cap));
        bytes(dst, n).set(data.subarray(0, n));
        return BigInt(n);
      } catch (e) { return -1n; }
    },
    __tok_write_file: function (ptr, len, dptr, dlen) {
      try {
        fs.writeFileSync(text(ptr, len),
          Buffer.from(bytes(dptr, dlen)));
        return 1n;
      } catch (e) { return 0n; }
    },
    __tok_nargs: function () { return BigInt(argBytes.length); },
    __tok_arg_len: function (n) {
      n = Number(n);
      return (n >= 0 && n < argBytes.length)
        ? BigInt(argBytes[n].length) : 0n;
    },
    __tok_arg_copy: function (n, dst) {
      var b = argBytes[Number(n)];
      if (b) bytes(dst, b.length).set(b);
    },
    // demo extern fns for the differential suite
    host_add: function (a, b) { return a + b; },
    host_neg: function (a) { return -a; },
    host_scale: function (x, k) { return x * Number(k); }
  };
  return host;
}

function runWasm(wasmPath, tokArgs) {
  var data = fs.readFileSync(wasmPath);
  var bytes = new Uint8Array(data.length);
  bytes.set(data);
  if (!WebAssembly.validate(bytes)) {
    process.stderr.write("wasm_host: invalid module\n");
    return 2;
  }
  if (process.env.TOK_WASM_FORCE_FALLBACK) {
    globalThis.__tokWasmForceFallback = true;
  }
  var host = makeHost(tokArgs);
  var module = new WebAssembly.Module(bytes);
  // stub any other env imports (undeclared demo externs) with 0
  WebAssembly.Module.imports(module).forEach(function (im) {
    if (im.module === "env" && !(im.name in host.env)) {
      host.env[im.name] = function () { return 0n; };
    }
  });
  var instance = new WebAssembly.Instance(module,
    { env: host.env });
  host.memory = instance.exports.memory;
  var code = 0;
  try {
    instance.exports._start();
  } catch (e) {
    if (e && typeof e.tokExit === "number") {
      code = e.tokExit & 0xff;
    } else {
      // trap: the module already wrote its trap message
      if (process.env.TOK_WASM_DEBUG) {
        process.stderr.write("wasm_host trap: " +
          (e && e.message) + "\n");
      }
      code = 1;
    }
  }
  if (process.env.TOK_WASM_STATS &&
      typeof globalThis.__tokWasmStats === "function") {
    var s = globalThis.__tokWasmStats();
    process.stderr.write("tok-wasm stats " +
      JSON.stringify(s) + "\n");
  }
  return code;
}

if (typeof module !== "undefined" && require.main === module) {
  var wasmPath = process.argv[2];
  if (!wasmPath) {
    process.stderr.write(
      "usage: wasm_host.js prog.wasm [args...]\n");
    process.exitCode = 2;
  } else {
    process.exitCode = runWasm(wasmPath,
      [wasmPath].concat(process.argv.slice(3)));
  }
}
if (typeof module !== "undefined") {
  module.exports = { makeHost: makeHost, runWasm: runWasm };
}
