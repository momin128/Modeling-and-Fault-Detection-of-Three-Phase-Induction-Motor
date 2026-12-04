
#include <math.h>
#define N_RAW 8
#define N_FEAT 16
/* raw: ia, ib, ic, Ia_rms, Ib_rms, Ic_rms, speed_rpm, torque_nm  ->  16 features (raw + physics) */
static void compute_features(const float *r, float *f) {
    for (int i = 0; i < N_RAW; i++) f[i] = r[i];
    float alpha = (2.0f / 3.0f) * (r[0] - 0.5f * r[1] - 0.5f * r[2]);
    float beta = (r[1] - r[2]) / 1.7320508f;
    float Im = (r[3] + r[4] + r[5]) / 3.0f;
    float da = r[3] / Im - 1.0f, db = r[4] / Im - 1.0f, dc = r[5] / Im - 1.0f;
    float u = fabsf(da); if (fabsf(db) > u) u = fabsf(db); if (fabsf(dc) > u) u = fabsf(dc);
    f[8] = sqrtf(alpha * alpha + beta * beta); f[9] = Im;
    f[10] = da; f[11] = db; f[12] = dc; f[13] = u;
    f[14] = (3000.0f - r[6]) / 3000.0f; f[15] = r[7] / Im;
}
#include <stdint.h>
static const int8_t feat[75] = {13,14,6,5,6,4,-2,-2,15,-2,-2,15,15,-2,-2,7,-2,-2,6,5,15,-2,-2,15,-2,-2,6,4,-2,-2,-2,5,0,2,4,-2,-2,10,-2,-2,1,4,-2,-2,1,-2,-2,-2,12,13,6,-2,10,3,-2,-2,-2,-2,3,10,-2,14,5,-2,-2,0,-2,-2,13,6,-2,12,-2,-2,-2};
static const float thr[75] = {0.0276354867964983f,0.032736195251345634f,2928.0887451171875f,77.15947723388672f,2921.21533203125f,74.72163391113281f,-2.0f,-2.0f,2.027463436126709f,-2.0f,-2.0f,2.2058671712875366f,2.1390265226364136f,-2.0f,-2.0f,176.4360122680664f,-2.0f,-2.0f,2935.9251708984375f,80.53023147583008f,1.996465027332306f,-2.0f,-2.0f,2.084709405899048f,-2.0f,-2.0f,2938.365478515625f,84.96884536743164f,-2.0f,-2.0f,-2.0f,80.16111755371094f,-33.4697380065918f,77.39480590820312f,79.47394180297852f,-2.0f,-2.0f,-0.001123503694543615f,-2.0f,-2.0f,23.362656608223915f,79.93936157226562f,-2.0f,-2.0f,77.37834167480469f,-2.0f,-2.0f,-2.0f,-0.08199900761246681f,0.3651411533355713f,2854.324951171875f,-2.0f,0.17026783525943756f,115.09024810791016f,-2.0f,-2.0f,-2.0f,-2.0f,79.41315460205078f,-0.3651411533355713f,-2.0f,0.048567358404397964f,79.6351547241211f,-2.0f,-2.0f,-18.32584857940674f,-2.0f,-2.0f,0.36519797146320343f,2854.324951171875f,-2.0f,0.170453742146492f,-2.0f,-2.0f,-2.0f};
static const int16_t left[75] = {1,2,3,4,5,6,-1,-1,9,-1,-1,12,13,-1,-1,16,-1,-1,19,20,21,-1,-1,24,-1,-1,27,28,-1,-1,-1,32,33,34,35,-1,-1,38,-1,-1,41,42,-1,-1,45,-1,-1,-1,49,50,51,-1,53,54,-1,-1,-1,-1,59,60,-1,62,63,-1,-1,66,-1,-1,69,70,-1,72,-1,-1,-1};
static const int16_t right[75] = {48,31,18,11,8,7,-1,-1,10,-1,-1,15,14,-1,-1,17,-1,-1,26,23,22,-1,-1,25,-1,-1,30,29,-1,-1,-1,47,40,37,36,-1,-1,39,-1,-1,44,43,-1,-1,46,-1,-1,-1,58,57,52,-1,56,55,-1,-1,-1,-1,68,61,-1,65,64,-1,-1,67,-1,-1,74,71,-1,73,-1,-1,-1};
static const uint8_t cls[75] = {0,0,8,7,8,7,8,7,8,8,8,7,7,7,7,8,8,8,8,8,8,8,8,7,7,8,8,8,8,7,8,0,1,1,2,1,2,1,0,1,5,3,3,7,5,6,5,0,2,4,3,4,3,3,3,4,4,4,2,6,6,5,5,3,5,6,4,6,2,1,2,1,1,2,2};
static int predict(const float *x) { int n = 0; while (left[n] >= 0) n = (x[feat[n]] <= thr[n]) ? left[n] : right[n]; return cls[n]; }

#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int main(int argc, char **argv) {
    FILE *fi = fopen(argv[1], "rb"); int n; fread(&n, sizeof(int), 1, fi);
    float *raw = malloc(sizeof(float) * n * N_RAW); fread(raw, sizeof(float), (size_t)n * N_RAW, fi); fclose(fi);
    int *pred = malloc(sizeof(int) * n); float f[N_FEAT];
    int reps = atoi(argv[3]); volatile int sink = 0;
    clock_t t0 = clock();
    for (int k = 0; k < reps; k++)
        for (int i = 0; i < n; i++) { compute_features(raw + i * N_RAW, f); pred[i] = predict(f); sink += pred[i]; }
    double ns = 1e9 * (double)(clock() - t0) / CLOCKS_PER_SEC / ((double)n * reps);
    FILE *fo = fopen(argv[2], "wb"); fwrite(pred, sizeof(int), n, fo); fclose(fo);
    printf("%.1f\n", ns); return 0;
}
