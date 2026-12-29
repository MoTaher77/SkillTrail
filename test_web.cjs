const assert = require('node:assert/strict');
const html = require('node:fs').readFileSync('docs/index.html','utf8');
const parts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
new Function(parts[1][1]);
const scan = new Function(parts[0][1]+';return inspect')();
assert.deepEqual(scan('[x](Guide.md) scripts/demo.py ../shared/SKILL.md','guide.md\n../shared/SKILL.md').map(x=>x.status),['case','missing','ok']);
assert.deepEqual(scan('~~~\n../test.md\n~~~\n[x](https://a.com/scripts/b.py)',''),[]);
assert.equal(scan('[x](دليل%20المطور.md#section)','دليل المطور.md')[0].status,'ok');
assert.equal(scan('scripts/Test.py','scripts/TEST.py\nscripts/test.py')[0].status,'missing');
assert.equal(scan('[here](a/../SKILL.md)','')[0].status,'ok');
console.log('5 web checks passed');
const {makeZip,openZip,collect}=new Function(parts[0][1]+';return {makeZip,openZip,collect}')();
const {execFileSync}=require('node:child_process');
async function checkZip(){
 const compressed=execFileSync('python3',['-c',`
import io,sys,zipfile
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('skills/one/SKILL.md','[note](references/دليل.md)')
 z.writestr('skills/one/references/دليل.md','../../shared/SKILL.md')
 z.writestr('skills/shared/SKILL.md','../one/SKILL.md')
 z.writestr('skills/broken/SKILL.md','[x](missing.md)')
 z.writestr('skills/secret/SKILL.md','[x](credentials.json)')
 z.writestr('skills/secret/credentials.json','{}')
 z.writestr('skills/private.txt','unrelated')
sys.stdout.buffer.write(buf.getvalue())
`]);
 const list=openZip(compressed),entry='skills/one/SKILL.md';
 const result=await collect(list,entry);
 assert.equal(result.errors.length,0);
 assert.equal(result.files.size,3);
 assert.equal((await collect(list,'skills/broken/SKILL.md')).errors.length,1);
 await assert.rejects(collect(list,'skills/secret/SKILL.md'),/Excluded/);
 const bytes=new Uint8Array(await makeZip(result.files).arrayBuffer());
 const unpacked=await collect(openZip(bytes),entry);
 assert.deepEqual([...unpacked.files.keys()],[...result.files.keys()]);
 execFileSync('python3',['-c',`
import sys,zipfile,io
z=zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read()))
assert z.testzip() is None and len(z.namelist())==3
assert z.read('skills/one/references/دليل.md')==b'../../shared/SKILL.md'
`],{input:bytes});
 bytes[30+entry.length]^=1;
 await assert.rejects(collect(openZip(bytes),entry),/CRC/);
 assert.throws(()=>openZip(new Uint8Array([0,1])));
 assert.throws(()=>makeZip(new Map([['../escape.md',new Uint8Array()]])));
 console.log('ZIP import, transitive scan, export, independent Python read and failure checks passed');
}
checkZip().catch(err=>{console.error(err);process.exitCode=1});
const inspectLayouts=new Function(parts[0][1]+';return inspectLayouts')();
async function checkLayouts(){
 const src='repo-main/.agents/skills/brief/SKILL.md';
 const entries=new Map([[src,'Read ../common/SKILL.md'],
   ['repo-main/.agents/skills/common/SKILL.md','shared'],
   ['repo-main/.cursor/skills/brief/SKILL.md','user edits']]);
 const list=new Map([...entries].map(([key,text])=>{
   const bytes=new TextEncoder().encode(text);return [key,{size:bytes.length,read:async()=>bytes}]
 }));
 const result=await collect(list,src);
 const layouts=await inspectLayouts(list,src,result);
 assert.equal(layouts.agents.same,2);
 assert.deepEqual(layouts.cursor.conflicts,['.cursor/skills/brief/SKILL.md']);
 assert.equal(layouts.claude.conflicts.length,0);
 assert.equal(layouts.claude.entry,'.claude/skills/brief/SKILL.md');
 const bytes=new Uint8Array(await makeZip(layouts.claude.files).arrayBuffer());
 const unpacked=await collect(openZip(bytes),layouts.claude.entry);
 assert.equal(unpacked.files.size,2);
 assert.equal(unpacked.errors.length,0);
 assert.throws(()=>makeZip(new Map([['.agents/skills/brief/.env',new Uint8Array()]])));
 console.log('Project layout checks passed');
}
checkLayouts().catch(err=>{console.error(err);process.exitCode=1});
