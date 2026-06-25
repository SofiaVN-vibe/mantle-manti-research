FROM camofox-browser:135.0.1-x86_64

# Camofox 1.11.2's VirtualDisplay.get() is asynchronous. The upstream server
# currently passes its Promise to Camoufox, producing DISPLAY=[object Promise].
RUN sed -i 's/vdDisplay = localVirtualDisplay.get();/vdDisplay = await localVirtualDisplay.get();/' /app/server.js
RUN sed -i 's/viewport: { width: 1280, height: 720 },/viewport: null,/' /app/server.js
