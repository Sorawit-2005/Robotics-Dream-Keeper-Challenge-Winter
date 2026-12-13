#include <algorithm>
#include <chrono>
#include <cmath>
#include <csignal>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include <unistd.h>

#include <opencv2/videoio.hpp>
#include "System.h"
#include "Tracking.h"

using Clock = std::chrono::steady_clock;
volatile std::sig_atomic_t interrupted = 0;

void requestStop(int)
{
    interrupted = 1;
}

int main(int argc, char **argv)
{
    const bool live = argc >= 4 && std::string(argv[3]) == "--live";
    const bool viewer = live ? argc == 7 && std::string(argv[6]) == "--viewer"
                             : argc == 5 && std::string(argv[4]) == "--viewer";
    if ((live && argc != 6 && !viewer) || (!live && argc != 4 && !viewer)) {
        std::cerr << "Usage: guardianbot_mono_video vocabulary settings video [--viewer]\n"
                  << "       guardianbot_mono_video vocabulary settings --live device {seconds|--continuous} [--viewer]\n";
        return 2;
    }

    try {
        std::signal(SIGINT, requestStop);
        std::signal(SIGTERM, requestStop);
        const bool continuous = live && std::string(argv[5]) == "--continuous";
        const bool timedLive = live && !continuous;
        const double seconds = timedLive ? std::stod(argv[5]) : 0.0;
        if (timedLive && (!std::isfinite(seconds) || seconds < 1 || seconds > 300)) {
            throw std::runtime_error("Live duration must be 1-300 seconds or --continuous.");
        }

        cv::VideoCapture capture;
        if (live) {
            capture.open(argv[4], cv::CAP_V4L2);
            if (capture.isOpened()) {
                capture.set(cv::CAP_PROP_FOURCC, cv::VideoWriter::fourcc('M', 'J', 'P', 'G'));
                capture.set(cv::CAP_PROP_FRAME_WIDTH, 640);
                capture.set(cv::CAP_PROP_FRAME_HEIGHT, 480);
                capture.set(cv::CAP_PROP_FPS, 15);
                capture.set(cv::CAP_PROP_BUFFERSIZE, 1);
            }
        } else {
            capture.open(argv[3], cv::CAP_FFMPEG);
        }

        const double fps = capture.get(cv::CAP_PROP_FPS);
        if (!capture.isOpened() || (!live && (!std::isfinite(fps) || fps <= 0))) {
            throw std::runtime_error("Cannot open the selected input or determine clip frame rate.");
        }
        if (live && static_cast<int>(capture.get(cv::CAP_PROP_FOURCC)) !=
                        cv::VideoWriter::fourcc('M', 'J', 'P', 'G')) {
            throw std::runtime_error("Camera did not negotiate MJPEG. Check the selected V4L2 device.");
        }

        cv::Mat frame;
        if (!capture.read(frame) || frame.empty()) {
            throw std::runtime_error("The selected input delivered no frames.");
        }
        if (live && (frame.cols != 640 || frame.rows != 480)) {
            throw std::runtime_error("Camera did not negotiate calibrated resolution 640x480.");
        }
        std::cout << (live ? "Live V4L2 MJPEG: " : "Video: ") << frame.cols << 'x' << frame.rows
                  << ", reported input rate " << fps << " FPS" << std::endl;

        std::ofstream poses("TrackedFrames.txt");
        std::ofstream status("FrameStatus.csv");
        if (!poses || !status) {
            throw std::runtime_error("Cannot create output files.");
        }
        poses << "# timestamp tx ty tz qx qy qz qw (monocular units)\n";
        poses << std::fixed << std::setprecision(9);
        status << "frame,timestamp_s,tracking_state,valid_pose,track_ms\n";
        status << std::fixed << std::setprecision(6);

        const auto startup = Clock::now();
        ORB_SLAM3::System slam(argv[1], argv[2], ORB_SLAM3::System::MONOCULAR, viewer);
        const auto start = Clock::now();
        std::cout << "Runner PID: " << getpid() << std::endl;
        if (continuous) {
            std::cout << "Continuous live: press Ctrl+C in the launching terminal to stop." << std::endl;
        }
        constexpr std::size_t recentTimingWindow = 4096;
        std::vector<double> trackingMs;
        std::size_t tracked = 0;
        std::size_t frames = 0;
        bool inputError = false;
        const auto elapsed = [start] {
            return std::chrono::duration<double>(Clock::now() - start).count();
        };

        try {
            // In live mode discard the negotiation frame taken before vocabulary loading.
            if (live && !interrupted && (!capture.read(frame) || frame.empty())) {
                inputError = true;
            }
            while (!interrupted && !inputError) {
                const double timestamp = live ? elapsed() : static_cast<double>(frames) / fps;
                const auto begin = Clock::now();
                const auto cameraFromWorld = slam.TrackMonocular(frame, timestamp);
                const double trackMs = std::chrono::duration<double, std::milli>(Clock::now() - begin).count();
                if (continuous && trackingMs.size() == recentTimingWindow) {
                    trackingMs[frames % recentTimingWindow] = trackMs;
                } else {
                    trackingMs.push_back(trackMs);
                }
                const int state = slam.GetTrackingState();
                bool validPose = false;
                if (state == ORB_SLAM3::Tracking::OK) {
                    const auto worldFromCamera = cameraFromWorld.inverse();
                    const auto translation = worldFromCamera.translation();
                    const auto rotation = worldFromCamera.unit_quaternion();
                    if (translation.allFinite() && rotation.coeffs().allFinite()) {
                        validPose = true;
                        ++tracked;
                        poses << timestamp << ' ' << translation.x() << ' ' << translation.y()
                              << ' ' << translation.z() << ' ' << rotation.x() << ' ' << rotation.y()
                              << ' ' << rotation.z() << ' ' << rotation.w() << '\n';
                    }
                }
                status << frames << ',' << timestamp << ',' << state << ',' << validPose
                       << ',' << trackMs << '\n';
                ++frames;
                if (frames % (live ? 30 : 120) == 0) {
                    std::cout << "Progress: " << frames << " frames, " << tracked
                              << " poses, state " << state << ", "
                              << frames / elapsed() << " FPS" << std::endl;
                }
                if (viewer && !live) {
                    std::this_thread::sleep_until(start + std::chrono::duration_cast<Clock::duration>(
                        std::chrono::duration<double>(static_cast<double>(frames) / fps)));
                }
                if (interrupted || (timedLive && elapsed() >= seconds)) {
                    break;
                }
                if (!capture.read(frame) || frame.empty()) {
                    inputError = live && !interrupted;
                    break;
                }
            }
        } catch (...) {
            slam.FinishViewer();
            slam.Shutdown();
            throw;
        }

        const double duration = elapsed();
        capture.release();

        std::sort(trackingMs.begin(), trackingMs.end());
        const auto percentile = [&](double fraction) {
            return trackingMs[static_cast<std::size_t>(std::ceil(fraction * trackingMs.size())) - 1];
        };
        std::cout << std::fixed << std::setprecision(2)
                  << "Stop reason: " << (inputError ? "camera read failed" : interrupted ? "signal" :
                                             live ? "time limit" : "end of clip") << '\n'
                  << "Processed frames: " << frames << '\n'
                  << "Frames with valid pose: " << tracked << '\n'
                  << "Valid-pose fraction: " << (frames ? 100.0 * tracked / frames : 0.0) << "%\n"
                  << "Processing time: " << duration << " s\n";
        if (frames) {
            std::cout << "Processing throughput: " << frames / duration << " FPS\n"
                      << "TrackMonocular: p50 " << percentile(0.5)
                      << " ms, p95 " << percentile(0.95) << " ms\n";
        }
        if (continuous && frames > recentTimingWindow) {
            std::cout << "Timing percentiles cover the last " << recentTimingWindow << " frames.\n";
        }
        std::cout << "SLAM startup: " << std::chrono::duration<double>(start - startup).count()
                  << " s" << std::endl;

        const auto shutdownStart = Clock::now();
        slam.FinishViewer();
        if (viewer) {
            std::cout << "Viewer joined" << std::endl;
        }
        slam.Shutdown();
        std::cout << "SLAM shutdown returned" << std::endl;
        if (tracked > 1) {
            slam.SaveKeyFrameTrajectoryTUM("KeyFrameTrajectory.txt");
        }
        poses.close();
        status.close();
        if (!poses || !status) {
            throw std::runtime_error("Cannot finish writing output files.");
        }

        std::cout << "Shutdown and output time: "
                  << std::chrono::duration<double>(Clock::now() - shutdownStart).count() << " s"
                  << std::endl;
        if (inputError) {
            return 4;
        }
        return tracked > 1 || interrupted ? 0 : 3;
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << '\n';
        return 1;
    }
}
