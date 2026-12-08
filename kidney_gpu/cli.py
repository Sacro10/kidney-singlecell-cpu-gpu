import argparse

def main():
    p=argparse.ArgumentParser(description='Kidney CPU/GPU portfolio workflow')
    subs=p.add_subparsers(dest='command',required=True)
    d=subs.add_parser('fetch'); d.add_argument('--cells',type=int,default=2000); d.add_argument('--root',default='data')
    r=subs.add_parser('run'); r.add_argument('--input',required=True); r.add_argument('--output',required=True); r.add_argument('--backend',choices=['cpu','gpu'],default='cpu')
    c=subs.add_parser('compare'); c.add_argument('left'); c.add_argument('right'); c.add_argument('--output',default='outputs/agreement.json')
    b=subs.add_parser('chart'); b.add_argument('results',nargs='+'); b.add_argument('--output',default='outputs/benchmark.png')
    args=p.parse_args()
    if args.command=='fetch':
        from .data import acquire
        if args.cells<0: p.error('--cells must be >=0 (0 means all kidney cells)')
        print(acquire(args.root,args.cells))
    elif args.command=='run':
        from .pipeline import run
        run(args.input,args.output,args.backend)
    elif args.command=='compare':
        from .compare import compare
        print(compare(args.left,args.right,args.output))
    else:
        from .plots import benchmark_chart
        benchmark_chart(args.results,args.output)

if __name__=='__main__': main()
