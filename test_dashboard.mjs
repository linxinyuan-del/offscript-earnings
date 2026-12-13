// Run locally with Node 18+ or in CI. Tests the compiled page with a small DOM substitute.
import {readFileSync} from "node:fs";
import {strict as assert} from "node:assert";
import {runInNewContext} from "node:vm";
const html=readFileSync("OffScript.html","utf8");
const nodes=new Map();
class Element {
  constructor(){this.style={};this.children=[];this.textContent="";this.value="";this.hidden=false;}
  set value(x){this._value=String(x)}
  get value(){return this._value}
  click(){this.onclick()}
  append(x){this.children.push(x)}
  setAttribute(k,v){this[k]=v}
  reset(){for(const a of nodes.values()) {a.value="";a.checked=false}}
  checkValidity(){return true}
  scrollIntoView(){}
}
for(const m of html.matchAll(/ id="([\w]+)"/g)){
  assert.ok(!nodes.has(m[1]),"Duplicate id "+m[1]);
  nodes.set(m[1],new Element());
}
const get=id=>nodes.get(id);
get("research").textContent=html.split('id="research" type="application/json">')[1].split("</script>")[0];
const document={getElementById:get,createElement:()=>new Element()};
const source=html.split("<script>")[1].split("</script>")[0];
runInNewContext(source,{document},{timeout:4000});
for(const t of ["MSFT","META","transfer","AAPL"]){
  get("issuer").value=t;
  get("issuer").onchange();
  get("tabResults").click();
  assert.ok(get("performance").innerHTML.includes("Financial only"));
  get("tabNew").click();
}
get("tabNew").click();
get("trial").click();
assert.equal(get("warning").textContent,"");
assert.equal(get("score").textContent,"64.52%");
assert.ok(get("stamp").textContent.includes("Experimental transfer"));
get("words").click();
assert.ok(get("described").innerHTML.includes("50.97%"));
get("tone").click();
assert.ok(!get("described").hidden);
get("permit").checked=false;
get("analyze").click();
assert.ok(get("warning").textContent.includes("Allow experimental transfer"));
get("clear").click();
get("analyze").click();
assert.ok(get("workspace").hidden);
console.log("Dashboard results, transfer demo and input checks passed.");
