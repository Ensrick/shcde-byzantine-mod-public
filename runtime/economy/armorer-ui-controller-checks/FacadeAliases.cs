// Test assembly only. The exact old/new consumer source files are compiled unchanged.
// These aliases replace the process-global/native admission facade, not storage state,
// import preparation, cargo publication, consumer activation or actor checkpoint code.
global using NativeStorageClient = ConsumerControllerFixture.StorageBoundary;
global using NativeStorageImportPlan = ConsumerControllerFixture.ImportBoundary;
