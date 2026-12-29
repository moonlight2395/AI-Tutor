// A tiny evaluator for Python conditions over row and col, with Python's own precedence.
// It parses the text itself, so nothing a visitor types is ever run as code.
function compile(source){
  const tokens=[];const re=/\s*(?:(\d+)|([A-Za-z_]\w*)|(\/\/|==|!=|<=|>=|[-+*%<>()&|^]))/y;
  let p=0;const src=source.trimEnd();
  if(!src.trim())throw Error("Type a condition, such as row == col");
  while(p<src.length){
    re.lastIndex=p;const m=re.exec(src);
    if(!m){
      const c=src.slice(p).trim()[0];
      throw Error(c==="="?"Use == to compare. A single = stores a value.":c==="/"?"Use // here. It divides and rounds down.":`SyntaxError: I do not know “${c}”`);
    }
    if(m[2]&&!["row","col","and","or","not","True","False"].includes(m[2]))throw Error(`NameError: “${m[2]}” is not defined. Use row and col.`);
    tokens.push(m[1]?{n:+m[1]}:{t:m[2]||m[3]});p=re.lastIndex;
  }
  let i=0,depth=0;
  const peek=()=>tokens[i]&&tokens[i].t, take=t=>peek()===t&&(i++,true);
  const mod=(a,b)=>((a%b)+b)%b;
  const div=b=>{if(b===0)throw Error("ZeroDivisionError");return b};
  const ops={"+":(a,b)=>a+b,"-":(a,b)=>a-b,"*":(a,b)=>a*b,"//":(a,b)=>Math.floor(a/div(b)),"%":(a,b)=>mod(a,div(b)),"&":(a,b)=>a&b,"|":(a,b)=>a|b,"^":(a,b)=>a^b};
  const cmp={"==":(a,b)=>+a===+b,"!=":(a,b)=>+a!==+b,"<":(a,b)=>a<b,">":(a,b)=>a>b,"<=":(a,b)=>a<=b,">=":(a,b)=>a>=b};
  const left=(names,next)=>()=>{let a=next();while(names.includes(peek())){const f=ops[tokens[i++].t],x=a,y=next();a=(r,c)=>f(+x(r,c),+y(r,c))}return a};
  function atom(){
    const k=tokens[i++];
    if(!k)throw Error("SyntaxError: something is missing at the end");
    if("n" in k)return()=>k.n;
    if(k.t==="row")return r=>r;if(k.t==="col")return(r,c)=>c;
    if(k.t==="True")return()=>true;if(k.t==="False")return()=>false;
    if(k.t==="("){if(++depth>40)throw Error("Too many brackets");const e=or();if(!take(")"))throw Error("SyntaxError: a bracket is never closed");depth--;return e}
    throw Error(`SyntaxError: “${k.t}” cannot go there`);
  }
  function unary(){let n=0,seen=false;while(peek()==="-"||peek()==="+"){seen=true;if(tokens[i++].t==="-")n++}const a=atom();return seen?(r,c)=>{const v=+a(r,c);return n%2?0-v:v}:a}
  const sum=left(["+","-"],left(["*","//","%"],unary));
  const bits=left(["|"],left(["^"],left(["&"],sum)));
  function compare(){
    const first=bits(),rest=[];
    while(cmp[peek()])rest.push([cmp[tokens[i++].t],bits()]);
    if(!rest.length)return first;
    return(r,c)=>{let a=first(r,c);for(const[f,g]of rest){const b=g(r,c);if(!f(a,b))return false;a=b}return true};
  }
  function not(){let n=0;while(take("not"))n++;const a=compare();return n?(r,c)=>n%2?!a(r,c):!!a(r,c):a}
  function and(){let a=not();while(take("and")){const x=a,y=not();a=(r,c)=>{const v=x(r,c);return v?y(r,c):v}}return a}
  function or(){let a=and();while(take("or")){const x=a,y=and();a=(r,c)=>{const v=x(r,c);return v?v:y(r,c)}}return a}
  const f=or();
  if(i<tokens.length)throw Error(`SyntaxError: “${tokens[i].t??tokens[i].n}” is not expected there`);
  return f;
}
if(typeof module!=="undefined")module.exports={compile};
