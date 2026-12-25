// Offscreen GLB motion proof renderer; no browser or camera access.
#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
#include <cstdio>
#include <vector>
#include <cmath>
#include <cstring>
static const char* program=R"METAL(
#include <metal_stdlib>
using namespace metal;
struct Pt {float4 pos,normal,base,params;};
struct Settings {float4x4 vp,light;float4 eye,key;};
struct Surf {float4 pos [[position]];float3 wp;float3 n;float3 color;float3 params;};
vertex float4 shadowv(const device Pt* points [[buffer(0)]],constant Settings& u [[buffer(1)]],constant float4x4* mats [[buffer(2)]],uint i [[vertex_id]]){
 Pt p=points[i];return u.light*mats[int(p.params.z)]*p.pos;
}
vertex Surf scenev(const device Pt* points [[buffer(0)]],constant Settings& u [[buffer(1)]],constant float4x4* mats [[buffer(2)]],uint i [[vertex_id]]){
 Pt p=points[i];float4x4 M=mats[int(p.params.z)];
 Surf out;float4 wp=M*p.pos;out.pos=u.vp*wp;out.wp=wp.xyz;
 out.n=normalize(p.normal.x*M[0].xyz/dot(M[0],M[0])+p.normal.y*M[1].xyz/dot(M[1],M[1])+p.normal.z*M[2].xyz/dot(M[2],M[2]));
 out.color=p.base.xyz;out.params=p.params.xyz;return out;
}
float exposure(Surf v,constant Settings &u,depth2d<float> tex,float3 n){
 float4 pr=u.light*float4(v.wp+n*.0017,1);
 float2 uv=pr.xy*float2(.5,-.5)+.5;
 if(min(uv.x,uv.y)<0||max(uv.x,uv.y)>1)return 1.;
 constexpr sampler s(coord::normalized,address::clamp_to_edge,filter::linear,compare_func::less_equal);
 float factor=0.;
 for(int i=0;i<24;i++){
 float ang=2.39996*float(i);
 float2 delta=float2(cos(ang),sin(ang))*sqrt(float(i)+.5)*.00057;
 factor+=tex.sample_compare(s,uv+delta,pr.z-.00034);
 }
 return factor/24.;
}
float contact(float2 p,float2 c,float2 r){float2 d=(p-c)/r;return exp(-dot(d,d));}
fragment float4 shaded(Surf v [[stage_in]],constant Settings &u [[buffer(1)]],depth2d<float> tex [[texture(0)]]){
 float3 n=normalize(v.n),L=normalize(u.key.xyz),V=normalize(u.eye.xyz-v.wp),h=normalize(L+V);
 float light=exposure(v,u,tex,n);
 float3 col=v.color;
 float m=v.params.y;float r=v.params.x;
 if(r<0.){
  float2 p=v.wp.xz, s=p*3.333;
  float2 d=abs(fract(s-.5)-.5)/max(fwidth(s),float2(.0001));
  float grid=1.-smoothstep(0.,.76,min(d.x,d.y));
  float fade=smoothstep(1.25,4.3,length(p));
  float occ=.21*contact(p,float2(0,-.28),float2(.65,1.0))+.19*contact(p,float2(0.,.1),float2(.84,.10))+.12*contact(p,float2(0,-.4),float2(.10,.68));
  for(int j=0;j<2;j++){float sg=j==0?1.:-1.;occ+=.22*contact(p,float2(sg*.57,.084),float2(.09,.20));}
  float3 floorC=mix(float3(.80,.815,.834),float3(.928,.94,.95),fade);
  floorC-=grid*.092*(1.-fade);
  floorC*=1.-occ-.185*(1.-light);
  return float4(floorC,1);
 }
 float nl=max(dot(n,L),0.);
 float nv=max(dot(n,V),0.);
 float rim=pow(1.-nv,4.);
 float3 ref=reflect(-V,n);
 float3 ambience=mix(float3(.268,.252,.244),float3(.62,.67,.76),smoothstep(-1.,.9,n.y));
 float3 bLight=normalize(float3(-.6,.75,.8));
 float3 fill=normalize(float3(.4,.3,.85));
 float3 li=ambience+float3(1.,.947,.885)*nl*(.22+.79*light)+float3(.33,.37,.43)*saturate(dot(n,bLight))+.14*saturate(dot(n,fill));
 float3 diff=col*li;
 float factor=pow(saturate(dot(n,h)),max(5.,4./pow(max(.18,r),2.)));
 float3 env=mix(float3(.093,.102,.129),float3(.72,.73,.75),smoothstep(-.2,.16,ref.y));
 env+=float3(1.6,1.56,1.5)*smoothstep(.9,.985,dot(ref,normalize(float3(.58,.85,-.36))));
 env+=.36*smoothstep(.76,.98,abs(ref.x))+.55*(1.-smoothstep(.02,.23,abs(ref.z+.27)))*smoothstep(-.2,.68,ref.y);
 float3 c=mix(diff,col*env,m);
 c+=mix(float3(.028),col*.29,m)*factor*(.25+.75*light);
 c+=rim*float3(.034,.038,.044)*(.5+saturate(dot(n,bLight)));
 c*=mix(.63,1.,smoothstep(0.,.12,v.wp.y));
 c=c/(1.+.19*max(c-.4,0.));
 return float4(c,1.);
}
)METAL";
static id<MTLDevice> dev;
static id<MTLCommandQueue> queue;
static id<MTLRenderPipelineState> sh,mainpipe;
static id<MTLDepthStencilState> zs;
static id<MTLBuffer> verts, inds;
static int ni, w0,h0,ns;
static id<MTLTexture> color,zbuf,out,shadowtex;
static id<MTLTexture> tex(int w,int h,MTLPixelFormat pf,int n,bool ms,bool shared,bool shader){
 MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:pf width:w height:h mipmapped:NO];
 if(ms){d.textureType=MTLTextureType2DMultisample;d.sampleCount=n;}
 d.storageMode=shared?MTLStorageModeShared:MTLStorageModePrivate;
 d.usage=shader?MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead:MTLTextureUsageRenderTarget;
 return [dev newTextureWithDescriptor:d];
}
extern "C" int boot(int w,int h){
 @autoreleasepool{
 dev=MTLCreateSystemDefaultDevice();if(!dev)return 0;w0=w;h0=h;ns=4;
 NSError *err=nil;id<MTLLibrary> lib=[dev newLibraryWithSource:[NSString stringWithUTF8String:program] options:nil error:&err];
 if(!lib){NSLog(@"%@",err);return 0;}
 queue=[dev newCommandQueue];
 MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];
 pd.vertexFunction=[lib newFunctionWithName:@"shadowv"];
 pd.depthAttachmentPixelFormat=MTLPixelFormatDepth32Float;
 sh=[dev newRenderPipelineStateWithDescriptor:pd error:&err];if(!sh){NSLog(@"%@",err);return 0;}
 pd.vertexFunction=[lib newFunctionWithName:@"scenev"];pd.fragmentFunction=[lib newFunctionWithName:@"shaded"];pd.rasterSampleCount=ns;
 pd.colorAttachments[0].pixelFormat=MTLPixelFormatBGRA8Unorm_sRGB;
 mainpipe=[dev newRenderPipelineStateWithDescriptor:pd error:&err];if(!mainpipe){NSLog(@"%@",err);return 0;}
 MTLDepthStencilDescriptor *dd=[MTLDepthStencilDescriptor new];dd.depthWriteEnabled=YES;dd.depthCompareFunction=MTLCompareFunctionLess;
 zs=[dev newDepthStencilStateWithDescriptor:dd];
 shadowtex=tex(2048,2048,MTLPixelFormatDepth32Float,1,false,false,true);
 color=tex(w,h,MTLPixelFormatBGRA8Unorm_sRGB,ns,true,false,false);
 zbuf=tex(w,h,MTLPixelFormatDepth32Float,ns,true,false,false);
 out=tex(w,h,MTLPixelFormatBGRA8Unorm_sRGB,1,false,true,false);
 return 1;
 }}
extern "C" void upload(float* v,int n,int* indices,int num){
 @autoreleasepool{
 verts=[dev newBufferWithBytes:v length:n*64 options:MTLResourceStorageModeShared];
 inds=[dev newBufferWithBytes:indices length:num*4 options:MTLResourceStorageModeShared];ni=num;
 }}
extern "C" int draw(float* u,float* matrices,int count,unsigned char *pix){
 @autoreleasepool{
 id<MTLCommandBuffer> cmd=[queue commandBuffer];
 for(int i=0;i<2;i++){
 MTLRenderPassDescriptor *desc=[MTLRenderPassDescriptor renderPassDescriptor];
 desc.depthAttachment.texture=i==0?shadowtex:zbuf;
 desc.depthAttachment.loadAction=MTLLoadActionClear;desc.depthAttachment.clearDepth=1.;
 desc.depthAttachment.storeAction=i==0?MTLStoreActionStore:MTLStoreActionDontCare;
 if(i==1){
 desc.colorAttachments[0].texture=color;desc.colorAttachments[0].resolveTexture=out;
 desc.colorAttachments[0].loadAction=MTLLoadActionClear;desc.colorAttachments[0].clearColor=MTLClearColorMake(.928,.94,.95,1.);
 desc.colorAttachments[0].storeAction=MTLStoreActionMultisampleResolve;
 }
 id<MTLRenderCommandEncoder> e=[cmd renderCommandEncoderWithDescriptor:desc];
 [e setRenderPipelineState:i==0?sh:mainpipe];[e setDepthStencilState:zs];
 [e setVertexBuffer:verts offset:0 atIndex:0];[e setVertexBytes:u length:160 atIndex:1];[e setVertexBytes:matrices length:count*64 atIndex:2];
 if(i==1){[e setFragmentTexture:shadowtex atIndex:0];[e setFragmentBytes:u length:160 atIndex:1];}
 [e drawIndexedPrimitives:MTLPrimitiveTypeTriangle indexCount:ni indexType:MTLIndexTypeUInt32 indexBuffer:inds indexBufferOffset:0];[e endEncoding];
 }
 [cmd commit];[cmd waitUntilCompleted];
 if(cmd.error){NSLog(@"%@",cmd.error);return 0;}
 [out getBytes:pix bytesPerRow:4*w0 fromRegion:MTLRegionMake2D(0,0,w0,h0) mipmapLevel:0];
 return 1;
 }}
