import { bootstrapApplication } from '@angular/platform-browser';
import { provideHttpClient } from '@angular/common/http';
import { AppComponent } from './app/app.component';
// OpenTelemetry browser setup (core v2.x deprecates 'addSpanProcessor')
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web';
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { registerInstrumentations } from '@opentelemetry/instrumentation';
import { DocumentLoadInstrumentation } from '@opentelemetry/instrumentation-document-load';
import { FetchInstrumentation } from '@opentelemetry/instrumentation-fetch';
import { XMLHttpRequestInstrumentation } from '@opentelemetry/instrumentation-xml-http-request';
import { ZoneContextManager } from '@opentelemetry/context-zone';
import { Resource } from '@opentelemetry/resources'; 
// eslint-disable-next-line import/no-internal-modules
// import { Resource } from '@opentelemetry/resources/build/esm/Resource'; 
// import * as otelRes from '@opentelemetry/resources';
// const ResourceCtor: any = (otelRes as any).Resource;


const exporter = new OTLPTraceExporter({
  url: 'http://localhost:8080/v1/traces'
});

const provider = new WebTracerProvider({
  // resource: new Resource({ 'service.name': 'angular-frontend' }),
  spanProcessors: [new BatchSpanProcessor(exporter)]
});

provider.register({ contextManager: new ZoneContextManager() });

registerInstrumentations({
  instrumentations: [
    new DocumentLoadInstrumentation(),
    new FetchInstrumentation({ propagateTraceHeaderCorsUrls: /.*/ }),
    new XMLHttpRequestInstrumentation({ propagateTraceHeaderCorsUrls: /.*/ })
  ]
});

bootstrapApplication(AppComponent, { providers: [provideHttpClient()] })
  .catch(err => console.error(err));
