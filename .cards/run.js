
const puppeteer=require('puppeteer-core');
const jobs=JSON.parse(process.argv[2]);
(async()=>{
  const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',
    args:['--no-sandbox','--disable-dev-shm-usage','--font-render-hinting=none','--hide-scrollbars'],headless:'new'});
  const p=await b.newPage();
  await p.setViewport({width:1080,height:1350,deviceScaleFactor:2});
  for(const j of jobs){
    await p.goto('file://'+j.html,{waitUntil:'networkidle0'});
    await p.evaluate(()=>document.fonts.ready);
    await new Promise(r=>setTimeout(r,350));
    await p.screenshot({path:j.out,type:'jpeg',quality:86});
  }
  await b.close(); console.log('ok');
})();
