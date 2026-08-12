pipeline {
    agent any

    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timeout(time: 30, unit: 'MINUTES')
    }

    // 环境变量：可在 Jenkins 全局配置中统一修改
    environment {
        PROJECT_DIR = 'playwright版'   // 相对于 workspace 根目录的项目子目录
    }

    parameters {
        choice(name: 'TEST_MODE', choices: ['all', 'login', 'purchase', 'smoke'], description: 'Test suite to run')
    }

    stages {
        // ========== 阶段1：环境准备 ==========
        stage('Setup Environment') {
            steps {
                bat """
                    cd /d ${WORKSPACE}\\${PROJECT_DIR}
                    if not exist venv\\Scripts\\activate.bat (
                        echo [Setup] Creating virtual environment...
                        python -m venv venv
                    )
                    call venv\\Scripts\\activate.bat
                    echo [Setup] Installing dependencies...
                    pip install -r requirements.txt -q
                    echo [Setup] Installing Playwright browsers...
                    python -m playwright install chromium
                """
            }
        }

        // ========== 阶段2：运行测试 ==========
        stage('Run Tests') {
            steps {
                bat """
                    cd /d ${WORKSPACE}\\${PROJECT_DIR}
                    call venv\\Scripts\\activate.bat
                    python run_tests.py ${TEST_MODE} --ci
                """
            }
        }
    }

    // ========== 结果收集（无论成功失败都执行）==========
    post {
        always {
            // 收集 JUnit XML 报告 → Jenkins 测试结果趋势图
            junit allowEmptyResults: true, testResults: "${PROJECT_DIR}/reports/junit_report.xml"

            // 归档 HTML 报告 + 截图等产物，可在 Jenkins 页面直接下载
            archiveArtifacts artifacts: "${PROJECT_DIR}/reports/**/*", allowEmptyArchive: true

            // 清理：删除 venv 避免占用磁盘（可选，下次构建会重新创建）
            // dir("${PROJECT_DIR}") { deleteDir() }
        }
        success {
            echo 'All tests passed or skipped!'
        }
        failure {
            echo 'Some tests failed - check the test report for details.'
        }
    }
}