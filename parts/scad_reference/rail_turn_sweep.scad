module rail_turn_sweep(section,lead,axis,angle,extra) {
        n=ceil(angle*2);
        m=len(section);
        points=[for(i=[-1:n+1], p=section)
            let(t=angle*max(0,min(n,i))/n, r=axis-p[1],
                b=i<0 ? -lead-extra : i>n ? lead+extra : 0)
            [p[0],lead+r*sin(t)+b*cos(t),axis-r*cos(t)+b*sin(t)]];
        sides=[for(i=[0:n+1],j=[0:m-1])
            let(a=i*m+j,b=i*m+(j+1)%m) [a,b,b+m,a+m]];
        polyhedron(points=points,faces=concat(
            [[for(j=[m-1:-1:0]) j]],sides,
            [[for(j=[0:m-1]) (n+2)*m+j]]),convexity=8);
    }