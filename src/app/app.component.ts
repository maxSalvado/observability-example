import { Component, OnDestroy, signal } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';

type QuoteResponse = { label: string;[k: string]: unknown };


@Component({
  selector: 'app-root',
  standalone: true,
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']
})



export class AppComponent implements OnDestroy {
  title = 'Observability Demo';
  delay = signal<number>(250);
  errorRate = signal<number>(0.2);
  loading = signal<boolean>(false);
  result = signal<any>(null);
  error = signal<string>('');
  autoActive = signal(false);
  lastError = signal<string | null>(null);
  lastStatus = signal<string>('');
  quote = signal<string>('');
  quoteText: string | null = '';

  private autoTimer: any = null;

  constructor(private http: HttpClient) { }

  callApi() {
    this.loading.set(true);
    this.result.set(null);
    this.error.set('');

    const url = `http://localhost:5000/api/sideral-pool?delay_ms=${this.delay()}&error_rate=${this.errorRate()}`;
    this.http.get(url).subscribe({
      next: (res) => { this.result.set(res); this.loading.set(false); this.quoteText = (res as any).label },
      error: (err) => { this.error.set(err?.error?.error || 'Request failed'); this.loading.set(false); }
    });
  }

  getQuote(): void {
    const params = new HttpParams()
      .set('delay', String(this.delay()))
      .set('error_rate', String(this.errorRate()));

    this.loading.set(true);
    this.lastError.set(null);

    this.http
      .get<QuoteResponse>('http://localhost:5000/api/sideral-pool', {
        params,
        observe: 'response',
      })
      .subscribe({
        next: (res) => {
          this.quote.set(res.body?.label ?? '(no quote)');
          this.quoteText = res.body?.label ?? null;
          this.lastStatus.set(`${res.status} ${res.statusText || ''}`.trim());
          this.loading.set(false);
        },
        error: (err) => {
          this.lastError.set(err?.message || 'Request failed');
          this.lastStatus.set(
            err?.status ? `${err.status} ${err.statusText || ''}`.trim() : 'network error'
          );
          this.loading.set(false);
        },
      });
  }

  toggleAutoRequests() {
    if (!this.autoActive()) {
      this.autoActive.set(true);
      this.autoTimer = setInterval(() => {
        // Random delay: 0..2000 ms
        const randDelay = Math.floor(Math.random() * 2001);

        // Random error rate: 0..1 in steps of 0.05
        const randError = Math.round(Math.random() * 20) / 20;

        // Update UI controls (signals) so the sliders show the active values
        this.delay.set(randDelay);
        this.errorRate.set(randError);

        // Fire the existing request
        this.getQuote();
      }, 200); // 5 req/sec
    } else {
      this.autoActive.set(false);
      clearInterval(this.autoTimer);
      this.autoTimer = null;
    }
  }


  ngOnDestroy() {
    if (this.autoTimer) clearInterval(this.autoTimer);
  }
}
