#!/usr/bin/env node
// Deterministic simulated protocol fixtures. These do not test real hardware or
// the native transport, authentication, framing, network loss, or JSCore APIs.
// Node's vm context is not a security boundary for untrusted JavaScript.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');
const dir = process.argv[2] || path.join(__dirname, '..', 'Control It', 'CommunityModules');

function load(id) {
  const module = JSON.parse(fs.readFileSync(path.join(dir, id + '.json'), 'utf8'));
  const ctx = vm.createContext({ module: { exports: {} }, variables: {}, sent: [], states: [] });
  vm.runInContext(`
    var engine = {
      setVariable: function(k,v) { variables[k]=String(v); },
      getVariable: function(k) { return variables[k] || ''; },
      setStatus: function(s,m) { states.push({status:s,message:m}); },
      osc: {
        encode: function(address,args) { return {address:address,args:args}; },
        decode: function(bytes) { return bytes; }
      }
    };
    var transport = {
      send: function(value) { sent.push(value); },
      sendBytes: function(value) { sent.push(value); },
      sendJSON: function(value) { sent.push(value); }
    };`, ctx, { timeout: 1000 });
  vm.runInContext(module.driverScript, ctx, { timeout: 1000, filename: id + '.js' });
  return ctx;
}
function run(ctx, script) { vm.runInContext(script, ctx, { timeout: 1000 }); }
function value(value) { return JSON.parse(JSON.stringify(value)); }

const tcp = load('vmix_switcher');
run(tcp, `module.exports.onTransportReady(transport, {}); module.exports.onAction(transport, 'vmix_cut', {}); module.exports.onMessage(transport, 'TALLY OK 120', []);`);
assert.deepStrictEqual(value(tcp.sent), ['SUBSCRIBE TALLY\r\n', 'TALLY\r\n', 'FUNCTION Cut\r\n']);
assert.strictEqual(tcp.variables.vmix_program_input, '1');
assert.strictEqual(tcp.variables.vmix_preview_input, '2');

const osc = load('behringer_x32');
run(osc, `module.exports.onTransportReady(transport, {}); module.exports.onAction(transport, 'x32_mute_ch1', {channel_id:'2'}); module.exports.onMessage(transport, '', {address:'/ch/02/mix/on',args:[1]});`);
assert.deepStrictEqual(value(osc.sent), [{address:'/xremote',args:[]}, {address:'/ch/02/mix/on',args:[0]}]);
assert.strictEqual(osc.variables.x32_ch_02_muted, 'false');

const websocket = load('obs_studio');
run(websocket, `module.exports.onConnect(transport, {}); module.exports.onMessage(transport, JSON.stringify({op:0,d:{rpcVersion:1}})); module.exports.onMessage(transport, JSON.stringify({op:2,d:{}})); module.exports.onMessage(transport, JSON.stringify({op:5,d:{eventType:'CurrentProgramSceneChanged',eventData:{sceneName:'Studio'}}}));`);
assert.deepStrictEqual(value(websocket.sent[0]), {op:1,d:{rpcVersion:1,eventSubscriptions:33}});
assert.strictEqual(websocket.states[websocket.states.length - 1].status, 'connected');
assert.strictEqual(websocket.variables.obs_current_scene, 'Studio');
console.log('TCP, OSC, and WebSocket driver fixtures passed (simulated).');
