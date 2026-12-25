#include <android/log.h>
#include <jni.h>
#include <limits.h>
#include <pthread.h>
#include <scoop_app.h>

typedef struct {
    int32_t initial_value;
} HostApi;

typedef struct {
    int32_t (*count)(int32_t delta, void *context);
    void *context;
} AppApi;

static AppApi app;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

static jint count(JNIEnv *env, jclass type, jint delta) {
    (void)type;
    // Serialize the callback and reuse its state across Activity recreation.
    pthread_mutex_lock(&lock);
    if (!app.count) {
        const HostApi host = {0};
        AppApi candidate = {0};
        ScoopAppError error = {0};
        int32_t status = scoop_app_init(&host, &candidate, &error);
        if (status != SCOOP_APP_INIT_OK || !candidate.count) {
            pthread_mutex_unlock(&lock);
            __android_log_print(ANDROID_LOG_ERROR, "Scoop", "appInit (%d): %.*s",
                status, error.length > INT_MAX ? INT_MAX : (int)error.length,
                error.bytes ? (const char *)error.bytes : "");
            jclass failure = (*env)->FindClass(env, "java/lang/IllegalStateException");
            if (failure) (*env)->ThrowNew(env, failure, "Scoop initialization failed, see logcat");
            return 0;
        }
        app = candidate;
    }
    jint result = app.count(delta, app.context);
    pthread_mutex_unlock(&lock);
    return result;
}

JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM *vm, void *reserved) {
    (void)reserved;
    JNIEnv *env;
    if ((*vm)->GetEnv(vm, (void **)&env, JNI_VERSION_1_6) != JNI_OK)
        return JNI_ERR;
    jclass type = (*env)->FindClass(env, "org/scooplang/android/MainActivity");
    if (!type) return JNI_ERR;
    const JNINativeMethod methods[] = {{"count", "(I)I", (void *)count}};
    jint result = (*env)->RegisterNatives(env, type, methods, 1);
    (*env)->DeleteLocalRef(env, type);
    return result == JNI_OK ? JNI_VERSION_1_6 : JNI_ERR;
}
