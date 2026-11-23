'use client'
import * as React from 'react'
import { ResponsiveContainer, Tooltip as RechartsTooltip } from 'recharts'
import { cn } from '@/lib/utils'
export function ChartContainer({ config, className, children }: { config: Record<string, { label: string; color: string }>; className?: string; children: React.ReactNode }) { return <div className={cn('h-[250px] w-full', className)} style={Object.fromEntries(Object.entries(config).map(([key, value]) => [`--color-${key}`, value.color])) as React.CSSProperties}><ResponsiveContainer>{children as React.ReactElement}</ResponsiveContainer></div> }
export const ChartTooltip = RechartsTooltip
export function ChartTooltipContent({ active, payload, label }: any) { if (!active || !payload?.length) return null; return <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg"><p className="mb-1 font-medium text-slate-500">{label}</p>{payload.map((item: any) => <div key={item.dataKey} className="flex items-center gap-2"><span className="size-2 rounded-full" style={{ background: item.color }} /><span className="text-slate-600">{item.name}</span><span className="ml-auto font-semibold text-slate-900">{item.value}%</span></div>)}</div> }
