using System;
using System.Threading;
using UnityEngine;
using UnityEngine.Scripting;
#if UNITY_EDITOR && UNITY_IOS
using UnityEditor;
using UnityEditor.Callbacks;
using UnityEditor.iOS.Xcode;
#endif
#if UNITY_IOS && !UNITY_EDITOR
using System.Runtime.InteropServices;
#elif UNITY_ANDROID && !UNITY_EDITOR && UNITY_6000_0_OR_NEWER
using UnityEngine.Android;
#endif

[assembly: AlwaysLinkAssembly]

namespace Qin.Unity.FramePacing
{
    public enum FrameRateTier
    {
        DeviceMaximum,
        Fps120 = 120,
        Fps60 = 60,
        Fps30 = 30
    }

    public enum DevicePressureLevel
    {
        Normal,
        Mild,
        High,
        Critical
    }

    public readonly struct DevicePressure
    {
        public DevicePressureLevel? Thermal { get; }
        public DevicePressureLevel Memory { get; }
        public bool? IsPowerSaving { get; }
        public bool HasSustainedFrameOverload { get; }

        public DevicePressure(DevicePressureLevel? thermal, DevicePressureLevel memory, bool? isPowerSaving, bool hasSustainedFrameOverload)
        {
            Thermal = thermal;
            Memory = memory;
            IsPowerSaving = isPowerSaving;
            HasSustainedFrameOverload = hasSustainedFrameOverload;
        }

        public DevicePressureLevel Level => (DevicePressureLevel)Math.Max(Math.Max((int)Thermal.GetValueOrDefault(), (int)Memory),
            IsPowerSaving == true || HasSustainedFrameOverload ? (int)DevicePressureLevel.High : 0);
    }

    public sealed class DevicePerformanceMonitor : IDisposable
    {
        private const double PlatformPollSeconds = 1d;
        private const double MemoryHoldSeconds = 30d;
        private const double FrameWindowSeconds = 1d;
        private const double SlowFrameMultiple = 1.2d;
        private const int SlowWindowsRequired = 3;

        private readonly MobileDeviceSignals _platform = new MobileDeviceSignals();
        private double _nextPlatformPoll;
        private int _pendingMemory;
        private DevicePressureLevel _memory;
        private double _memoryExpires;
        private double _frameWindowElapsed;
        private int _frameCount;
        private int _slowFrameCount;
        private int _slowWindows;

        public DevicePerformanceMonitor()
        {
#if UNITY_6000_0_OR_NEWER
            Application.memoryUsageChanged += OnMemoryUsageChanged;
#else
            Application.lowMemory += OnLowMemory;
#endif
        }

        public DevicePressure Sample(double now, float frameSeconds, double frameBudgetSeconds)
        {
            if (now >= _nextPlatformPoll)
            {
                _nextPlatformPoll = now + PlatformPollSeconds;
                _platform.Poll();
            }

            if (now >= _memoryExpires) _memory = DevicePressureLevel.Normal;
            DevicePressureLevel warning = (DevicePressureLevel)Interlocked.Exchange(ref _pendingMemory, 0);
            if (warning != DevicePressureLevel.Normal && warning >= _memory)
            {
                _memory = warning;
                _memoryExpires = now + MemoryHoldSeconds;
            }

            if (frameBudgetSeconds > 0d && frameSeconds > 0f) SampleFrame(frameSeconds, frameBudgetSeconds);
            return new DevicePressure(_platform.Thermal, _memory, _platform.IsPowerSaving, _slowWindows >= SlowWindowsRequired);
        }

        public void ResetFrameSamples()
        {
            _frameWindowElapsed = 0d;
            _frameCount = _slowFrameCount = _slowWindows = 0;
        }

        public void ResumeSampling()
        {
            _nextPlatformPoll = 0d;
            ResetFrameSamples();
        }

        public void Dispose()
        {
#if UNITY_6000_0_OR_NEWER
            Application.memoryUsageChanged -= OnMemoryUsageChanged;
#else
            Application.lowMemory -= OnLowMemory;
#endif
            _platform.Dispose();
        }

        private void SampleFrame(float frameSeconds, double frameBudgetSeconds)
        {
            // A single long hitch contributes at most one quarter of a window.
            _frameWindowElapsed += Math.Min(frameSeconds, FrameWindowSeconds / 4d);
            _frameCount++;
            if (frameSeconds > frameBudgetSeconds * SlowFrameMultiple) _slowFrameCount++;
            if (_frameWindowElapsed < FrameWindowSeconds) return;

            _slowWindows = _slowFrameCount * 2 >= _frameCount ? Math.Min(_slowWindows + 1, SlowWindowsRequired) : 0;
            _frameWindowElapsed = 0d;
            _frameCount = _slowFrameCount = 0;
        }

#if UNITY_6000_0_OR_NEWER
        private void OnMemoryUsageChanged(in ApplicationMemoryUsageChange change)
        {
            switch (change.memoryUsage)
            {
                case ApplicationMemoryUsage.High:
                    RecordMemoryWarning(DevicePressureLevel.High);
                    break;
                case ApplicationMemoryUsage.Critical:
                    RecordMemoryWarning(DevicePressureLevel.Critical);
                    break;
            }
        }
#else
        private void OnLowMemory() => RecordMemoryWarning(DevicePressureLevel.Critical);
#endif

        private void RecordMemoryWarning(DevicePressureLevel warning)
        {
            int pressure = (int)warning;
            int pending = Volatile.Read(ref _pendingMemory);
            while (pressure > pending)
            {
                int previous = Interlocked.CompareExchange(ref _pendingMemory, pressure, pending);
                if (previous == pending) return;
                pending = previous;
            }
        }
    }

    public static class FrameRatePolicy
    {
        public static FrameRateTier Select(FrameRateTier current, DevicePressure pressure)
        {
            // System pressure can skip tiers. Frame overload alone steps down one tier at a time.
            if (pressure.Level == DevicePressureLevel.Critical) return FrameRateTier.Fps30;
            bool limitHighRates = pressure.Thermal == DevicePressureLevel.High ||
                pressure.Memory == DevicePressureLevel.High || pressure.IsPowerSaving == true;
            if (limitHighRates && current is (FrameRateTier.DeviceMaximum or FrameRateTier.Fps120)) return FrameRateTier.Fps60;

            if (!pressure.HasSustainedFrameOverload)
                return pressure.Thermal == DevicePressureLevel.Mild && current == FrameRateTier.DeviceMaximum ? FrameRateTier.Fps120 : current;

            return current switch
            {
                FrameRateTier.DeviceMaximum => FrameRateTier.Fps120,
                FrameRateTier.Fps120 => FrameRateTier.Fps60,
                FrameRateTier.Fps60 => FrameRateTier.Fps30,
                _ => current
            };
        }
    }

    // Games choose the entry tier and the hold time. The detector never changes a frame limit.
    public sealed class StepwiseFrameRatePolicy
    {
        private readonly double _pressureHoldSeconds;
        private double _pressureSince = double.NaN;

        public StepwiseFrameRatePolicy(double pressureHoldSeconds)
        {
            if (!(pressureHoldSeconds > 0d) || double.IsInfinity(pressureHoldSeconds))
                throw new ArgumentOutOfRangeException(nameof(pressureHoldSeconds));
            _pressureHoldSeconds = pressureHoldSeconds;
        }

        public void Reset() => _pressureSince = double.NaN;

        public FrameRateTier Select(FrameRateTier current, DevicePressure pressure, double now)
        {
            if (pressure.Level == DevicePressureLevel.Normal || current == FrameRateTier.Fps30)
            {
                Reset();
                return current;
            }

            if (double.IsNaN(_pressureSince)) _pressureSince = now;
            // The monitor already requires three slow-frame windows and resets them on a tier change.
            if (!pressure.HasSustainedFrameOverload && now - _pressureSince < _pressureHoldSeconds)
                return current;

            _pressureSince = now;
            return current switch
            {
                FrameRateTier.DeviceMaximum => FrameRateTier.Fps120,
                FrameRateTier.Fps120 => FrameRateTier.Fps60,
                FrameRateTier.Fps60 => FrameRateTier.Fps30,
                _ => current
            };
        }
    }

    public static class FrameRateLimiter
    {
        public static int Target(FrameRateTier tier, double refreshRate)
        {
            return tier switch
            {
                FrameRateTier.DeviceMaximum => HasDisplayRate(refreshRate) ? (int)Math.Ceiling(refreshRate) : 60,
                FrameRateTier.Fps120 or FrameRateTier.Fps60 or FrameRateTier.Fps30 => (int)tier,
                _ => throw new ArgumentOutOfRangeException(nameof(tier), tier, "Unsupported frame rate tier.")
            };
        }

        public static int Apply(FrameRateTier tier, double refreshRate)
        {
            int target = Target(tier, refreshRate);
            if (Application.targetFrameRate != target) Application.targetFrameRate = target;
            return target;
        }

        public static double FrameBudgetSeconds(int target, double refreshRate)
        {
            if (target <= 0 || !HasDisplayRate(refreshRate)) return 0d;
            return Math.Max(1d, Math.Ceiling(Math.Round(refreshRate) / target)) / refreshRate;
        }

        private static bool HasDisplayRate(double rate) => rate >= 1d && rate <= int.MaxValue;
    }

    [AddComponentMenu("")]
    public sealed class MobileFramePacing : MonoBehaviour
    {
        private const double RefreshCheckSeconds = 1d;
        private static MobileFramePacing _instance;
        private static FrameRateTier _startingTier = FrameRateTier.DeviceMaximum;
        private static bool _adaptive = true;
        private static Func<FrameRateTier, DevicePressure, FrameRateTier> _selectTier = FrameRatePolicy.Select;

        private DevicePerformanceMonitor _monitor;
        private FrameRateTier _tier;
        private DevicePressure _pressure;
        private double _displayRefreshRate;
        private double _maximumRefreshRate;
        private Vector2Int _displaySize;
        private double _nextDisplayCheck;
        private double _frameBudget;
        private int _target;
        private int _previousTarget;
        private bool _paused;

        public static DevicePressure CurrentPressure => _instance != null ? _instance._pressure : default;
        public static FrameRateTier? CurrentTier => _instance != null ? _instance._tier : (FrameRateTier?)null;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetSession()
        {
            _instance = null;
            _startingTier = FrameRateTier.DeviceMaximum;
            _adaptive = true;
            _selectTier = FrameRatePolicy.Select;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void StartMobilePlayer()
        {
            if (!Application.isMobilePlatform || _instance != null || Application.targetFrameRate != -1) return;
            GameObject host = new GameObject(nameof(MobileFramePacing));
            DontDestroyOnLoad(host);
            host.AddComponent<MobileFramePacing>();
        }

        private void OnEnable()
        {
            if (_instance != null || Application.targetFrameRate != -1)
            {
                enabled = false;
                return;
            }

            _instance = this;
            _paused = false;
            _previousTarget = Application.targetFrameRate;
            _target = _previousTarget;
            _monitor = new DevicePerformanceMonitor();
            StartMode(Time.realtimeSinceStartupAsDouble);
        }

        private void OnDisable()
        {
            if (_instance != this) return;
            _instance = null;
            _monitor.Dispose();
            _monitor = null;
            if (Application.targetFrameRate == _target) Application.targetFrameRate = _previousTarget;
        }

        private void OnApplicationPause(bool paused)
        {
            _paused = paused;
            if (paused || _monitor == null) return;
            _monitor.ResumeSampling();
            _nextDisplayCheck = 0d;
        }

        private void Update()
        {
            if (!_paused) Advance(Time.realtimeSinceStartupAsDouble, Time.unscaledDeltaTime);
        }

        private void StartMode(double now)
        {
            _monitor.ResetFrameSamples();
            _pressure = _monitor.Sample(now, 0f, 0d);
            _nextDisplayCheck = 0d;
            ApplyTier(_adaptive ? _selectTier(_startingTier, _pressure) : _startingTier, now);
        }

        private void Advance(double now, float frameSeconds)
        {
            if (Application.targetFrameRate != _target)
            {
                enabled = false;
                return;
            }

            _pressure = _monitor.Sample(now, frameSeconds, _adaptive ? _frameBudget : 0d);
            FrameRateTier tier = _adaptive ? _selectTier(_tier, _pressure) : _tier;
            if (tier != _tier || now >= _nextDisplayCheck) ApplyTier(tier, now);
        }

        private void ApplyTier(FrameRateTier tier, double now)
        {
            if (now >= _nextDisplayCheck || tier != _tier)
            {
                Resolution display = Screen.currentResolution;
                double refresh = display.refreshRateRatio.value;
                Vector2Int size = new Vector2Int(display.width, display.height);
                if (tier == FrameRateTier.DeviceMaximum &&
                    (_maximumRefreshRate <= 0d || tier != _tier || size != _displaySize || refresh != _displayRefreshRate))
                    _maximumRefreshRate = MobileDeviceSignals.MaximumRefreshRate(refresh);
                _displaySize = size;
                _displayRefreshRate = refresh;
                _nextDisplayCheck = now + RefreshCheckSeconds;
            }

            int target = FrameRateLimiter.Apply(tier, tier == FrameRateTier.DeviceMaximum ? _maximumRefreshRate : _displayRefreshRate);
            double budget = FrameRateLimiter.FrameBudgetSeconds(target, _displayRefreshRate);
            if (tier != _tier || Math.Abs(budget - _frameBudget) > _frameBudget * 0.02d) _monitor.ResetFrameSamples();
            _tier = tier;
            _target = target;
            _frameBudget = budget;
        }

        public static void BeginMode(FrameRateTier startingTier, bool adaptive = true,
            Func<FrameRateTier, DevicePressure, FrameRateTier> selectTier = null)
        {
            FrameRateLimiter.Target(startingTier, 0d);
            _startingTier = startingTier;
            _adaptive = adaptive;
            _selectTier = selectTier ?? FrameRatePolicy.Select;
            if (_instance != null && Application.targetFrameRate == _instance._target)
                _instance.StartMode(Time.realtimeSinceStartupAsDouble);
        }
    }

#if UNITY_EDITOR && UNITY_IOS
    internal static class IOSFramePacingBuild
    {
        [PostProcessBuild(100)]
        private static void EnableHighRefreshRates(BuildTarget target, string exportPath)
        {
            if (target != BuildTarget.iOS) return;
            string file = System.IO.Path.Combine(exportPath, "Info.plist");
            PlistDocument plist = new PlistDocument();
            plist.ReadFromFile(file);
            const string key = "CADisableMinimumFrameDurationOnPhone";
            if (plist.root.values.TryGetValue(key, out PlistElement entry) &&
                entry is PlistElementBoolean flag && flag.value) return;
            plist.root.SetBoolean(key, true);
            plist.WriteToFile(file);
        }
    }
#endif

    sealed class MobileDeviceSignals : IDisposable
    {
#if UNITY_IOS && !UNITY_EDITOR
        [DllImport("__Internal")]
        private static extern int QinFramePacingThermalLevel();

        [DllImport("__Internal")]
        private static extern int QinFramePacingMaximumRefreshRate();

        [DllImport("__Internal")]
        private static extern int QinFramePacingPowerSaveMode();
#elif UNITY_ANDROID && !UNITY_EDITOR
        private AndroidJavaObject _powerManager;
        private bool _thermalSupported;
        private bool _powerUnavailable;
#endif
        public DevicePressureLevel? Thermal { get; private set; }
        public bool? IsPowerSaving { get; private set; }

        // A menu cap may have put the Android display in a slower mode of the same resolution.
        public static double MaximumRefreshRate(double activeRate)
        {
#if UNITY_IOS && !UNITY_EDITOR
            int maximum = QinFramePacingMaximumRefreshRate();
            return maximum > 0 ? maximum : activeRate;
#elif UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                using AndroidJavaClass version = new AndroidJavaClass("android.os.Build$VERSION");
                if (version.GetStatic<int>("SDK_INT") < 23) return activeRate;
                using AndroidJavaClass player = new AndroidJavaClass("com.unity3d.player.UnityPlayer");
                using AndroidJavaObject activity = player.GetStatic<AndroidJavaObject>("currentActivity");
                if (activity == null) return activeRate;
                using AndroidJavaObject manager = activity.Call<AndroidJavaObject>("getWindowManager");
                using AndroidJavaObject display = manager.Call<AndroidJavaObject>("getDefaultDisplay");
                using AndroidJavaObject current = display.Call<AndroidJavaObject>("getMode");
                int width = current.Call<int>("getPhysicalWidth");
                int height = current.Call<int>("getPhysicalHeight");
                AndroidJavaObject[] modes = display.Call<AndroidJavaObject[]>("getSupportedModes");
                double maximum = activeRate > 0d ? activeRate : 0d;
                try
                {
                    foreach (AndroidJavaObject mode in modes)
                        if (mode.Call<int>("getPhysicalWidth") == width && mode.Call<int>("getPhysicalHeight") == height)
                            maximum = Math.Max(maximum, mode.Call<float>("getRefreshRate"));
                }
                finally
                {
                    foreach (AndroidJavaObject mode in modes) mode.Dispose();
                }
                return maximum;
            }
            catch (AndroidJavaException)
            {
                return activeRate;
            }
#else
            return activeRate;
#endif
        }

        public void Poll()
        {
#if UNITY_IOS && !UNITY_EDITOR
            int thermal = QinFramePacingThermalLevel();
            Thermal = thermal >= 0 && thermal <= (int)DevicePressureLevel.Critical ? (DevicePressureLevel)thermal : (DevicePressureLevel?)null;
            int power = QinFramePacingPowerSaveMode();
            IsPowerSaving = power >= 0 ? power != 0 : (bool?)null;
#elif UNITY_ANDROID && !UNITY_EDITOR
            if (_powerUnavailable) return;
            try
            {
                if (_powerManager == null)
                {
#if UNITY_6000_0_OR_NEWER
                    AndroidJavaObject context = AndroidApplication.currentContext;
#else
                    using AndroidJavaClass player = new AndroidJavaClass("com.unity3d.player.UnityPlayer");
                    using AndroidJavaObject context = player.GetStatic<AndroidJavaObject>("currentActivity");
#endif
                    if (context == null) return;
                    _powerManager = context.Call<AndroidJavaObject>("getSystemService", "power");
                    if (_powerManager == null) return;
                    using AndroidJavaClass version = new AndroidJavaClass("android.os.Build$VERSION");
                    _thermalSupported = version.GetStatic<int>("SDK_INT") >= 29;
                }

                IsPowerSaving = _powerManager.Call<bool>("isPowerSaveMode");
                if (_thermalSupported) PollAndroidThermal();
            }
            catch (AndroidJavaException error)
            {
                _powerUnavailable = true;
                Thermal = null;
                IsPowerSaving = null;
                Dispose();
                Debug.LogWarning("Qin Mobile Frame Pacing could not read Android power state. " + error.Message);
            }
#endif
        }

#if UNITY_ANDROID && !UNITY_EDITOR
        private void PollAndroidThermal()
        {
            try
            {
                int status = _powerManager.Call<int>("getCurrentThermalStatus");
                Thermal = status switch
                {
                    0 => DevicePressureLevel.Normal,
                    1 => DevicePressureLevel.Mild,
                    2 => DevicePressureLevel.High,
                    >= 3 => DevicePressureLevel.Critical,
                    _ => (DevicePressureLevel?)null
                };
            }
            catch (AndroidJavaException error)
            {
                _thermalSupported = false;
                Thermal = null;
                Debug.LogWarning("Qin Mobile Frame Pacing could not read Android thermal state. " + error.Message);
            }
        }
#endif

        public void Dispose()
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            _powerManager?.Dispose();
            _powerManager = null;
#endif
        }
    }
}
