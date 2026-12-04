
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
static const int8_t feat[27] = {13,14,6,5,-2,-2,6,-2,-2,5,0,-2,-2,-2,12,13,14,-2,-2,-2,10,10,-2,-2,13,-2,-2};
static const float thr[27] = {0.0276354867964983f,0.032736195251345634f,2928.0887451171875f,77.15947723388672f,-2.0f,-2.0f,2935.9251708984375f,-2.0f,-2.0f,80.16111755371094f,-33.4697380065918f,-2.0f,-2.0f,-2.0f,-0.08199900761246681f,0.3651411533355713f,0.04855837859213352f,-2.0f,-2.0f,-2.0f,0.01564489398151636f,-0.3651411533355713f,-2.0f,-2.0f,0.36519797146320343f,-2.0f,-2.0f};
static const int16_t left[27] = {1,2,3,4,-1,-1,7,-1,-1,10,11,-1,-1,-1,15,16,17,-1,-1,-1,21,22,-1,-1,25,-1,-1};
static const int16_t right[27] = {14,9,6,5,-1,-1,8,-1,-1,13,12,-1,-1,-1,20,19,18,-1,-1,-1,24,23,-1,-1,26,-1,-1};
static const uint8_t cls[27] = {0,0,8,7,8,7,8,8,8,0,1,1,5,0,2,4,3,3,4,4,2,6,6,5,2,1,2};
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
