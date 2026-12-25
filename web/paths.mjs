import {fileURLToPath} from 'node:url'
import {resolve} from 'node:path'

const code = fileURLToPath(new URL('..',import.meta.url))
const data = resolve(process.env.BENCH_DATA || resolve(code,'../数据'))
export const base = resolve(process.env.BENCH_WORK || resolve(data,'运行'))
