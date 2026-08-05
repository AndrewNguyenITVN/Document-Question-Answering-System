import type { RetrievalEvaluationQuestion } from "@/types/api";

export const CLOUD_COMPUTING_PDF_PATH =
  "C:\\Users\\Admin\\Documents\\25-26\\CloudComputing\\Cloud-Computing-Cambridge-University-Press-2017-Sandeep-Bhowmik.pdf";

export const CLOUD_COMPUTING_EVAL_QUESTIONS: RetrievalEvaluationQuestion[] = [
  {
    id: 1,
    chapter: "Introduction",
    question: "Cloud computing là gì?",
    answer:
      "Cloud computing là mô hình cung cấp các dịch vụ tính toán như lưu trữ, xử lý, mạng, nền tảng và phần mềm thông qua Internet, cho phép người dùng sử dụng tài nguyên khi cần và trả phí theo mức sử dụng.",
  },
  {
    id: 2,
    chapter: "Introduction",
    question: "Vì sao cloud computing được xem là một mô hình mới thay thế cho traditional computing?",
    answer:
      "Vì nó giúp người dùng không phải tự mua, cài đặt và quản lý toàn bộ hạ tầng, nền tảng và phần mềm. Thay vào đó, các tài nguyên được nhà cung cấp cloud chuẩn bị sẵn và cung cấp dưới dạng dịch vụ.",
  },
  {
    id: 3,
    chapter: "Introduction",
    question: "Những hạn chế chính của traditional computing đối với doanh nghiệp là gì?",
    answer:
      "Doanh nghiệp phải đầu tư ban đầu lớn cho hạ tầng, tự bảo trì phần cứng và phần mềm, thường xuyên nâng cấp hệ thống, khó mở rộng nhanh và dễ lãng phí tài nguyên do phải dự đoán công suất trước.",
  },
  {
    id: 4,
    chapter: "Introduction",
    question: "Những khó khăn của người dùng cá nhân trong traditional computing là gì?",
    answer:
      "Người dùng cá nhân phải mua thiết bị, cài phần mềm, trả phí bản quyền, bảo trì phần cứng, xử lý lỗi và thường phải thay máy khi phần cứng lỗi thời.",
  },
  {
    id: 5,
    chapter: "Introduction",
    question: "Ba lớp cơ bản của computing là gì?",
    answer:
      "Ba lớp cơ bản là Infrastructure, Platform và Application. Infrastructure là tài nguyên phần cứng; Platform là môi trường để phát triển và chạy ứng dụng; Application là phần mềm mà người dùng cuối trực tiếp sử dụng.",
  },
  {
    id: 6,
    chapter: "Introduction",
    question: "Infrastructure trong ba lớp computing bao gồm những gì?",
    answer:
      "Infrastructure bao gồm các tài nguyên vật lý như bộ xử lý, bộ nhớ, thiết bị lưu trữ, mạng, máy chủ và các điều kiện vận hành như điện, làm mát và không gian đặt thiết bị.",
  },
  {
    id: 7,
    chapter: "Introduction",
    question: "Platform trong computing có vai trò gì?",
    answer:
      "Platform là môi trường chạy ứng dụng, thường gồm phần cứng, hệ điều hành, runtime, thư viện và công cụ phát triển như JDK hoặc .NET.",
  },
  {
    id: 8,
    chapter: "Introduction",
    question: "Application layer là gì?",
    answer:
      "Application layer là lớp phần mềm mà người dùng cuối tương tác trực tiếp, ví dụ như trình soạn thảo văn bản, ứng dụng doanh nghiệp, trò chơi, email hoặc phần mềm quản lý.",
  },
  {
    id: 9,
    chapter: "Introduction",
    question: "Cloud computing giống dịch vụ điện nước ở điểm nào?",
    answer:
      "Người dùng có thể sử dụng tài nguyên tính toán khi cần mà không cần biết chi tiết hạ tầng phía sau được xây dựng và vận hành như thế nào, sau đó trả tiền dựa trên mức sử dụng.",
  },
  {
    id: 10,
    chapter: "Introduction",
    question: "Vì sao cloud computing giúp giảm yêu cầu phần cứng ở phía người dùng?",
    answer:
      "Vì các tác vụ tính toán nặng được xử lý trên hạ tầng cloud từ xa, thiết bị của người dùng chủ yếu cần kết nối Internet và giao diện truy cập như trình duyệt hoặc ứng dụng nhẹ.",
  },
  {
    id: 11,
    chapter: "Introduction",
    question: "Các ví dụ quen thuộc về việc người dùng đã sử dụng cloud computing là gì?",
    answer:
      "Các dịch vụ như Gmail, Yahoo Mail, Facebook, Twitter, chia sẻ ảnh và video trực tuyến là những ví dụ quen thuộc vì dữ liệu và phần mềm chính nằm trên máy chủ của nhà cung cấp, không nằm hoàn toàn trên thiết bị cá nhân.",
  },
  {
    id: 12,
    chapter: "Introduction",
    question: "Những yếu tố công nghệ thúc đẩy cloud adoption là gì?",
    answer:
      "Các yếu tố chính gồm kết nối mạng tốc độ cao, sự phát triển của web technology, khả năng tính toán hiệu năng cao, ảo hóa và khả năng tiêu chuẩn hóa dịch vụ cloud.",
  },
  {
    id: 13,
    chapter: "Introduction",
    question: "Những yếu tố kinh doanh thúc đẩy doanh nghiệp chuyển sang cloud là gì?",
    answer:
      "Cloud giúp giảm chi phí đầu tư ban đầu, giảm chi phí vận hành, tăng tốc độ triển khai hệ thống, hỗ trợ mở rộng linh hoạt, tăng tính di động và giúp doanh nghiệp tập trung vào hoạt động cốt lõi.",
  },
  {
    id: 14,
    chapter: "Evolution and Enabling Technologies",
    question: "Cloud computing phát triển từ những mô hình tính toán nào?",
    answer:
      "Cloud computing phát triển từ nhiều mô hình và công nghệ trước đó như distributed computing, cluster computing, grid computing, utility computing, autonomic computing, virtualization và web services.",
  },
  {
    id: 15,
    chapter: "Evolution and Enabling Technologies",
    question: "Cluster computing là gì?",
    answer:
      "Cluster computing là mô hình kết nối nhiều máy tính lại với nhau để hoạt động như một hệ thống thống nhất, thường nhằm tăng hiệu năng, độ sẵn sàng hoặc khả năng xử lý song song.",
  },
  {
    id: 16,
    chapter: "Evolution and Enabling Technologies",
    question: "Grid computing khác cloud computing như thế nào?",
    answer:
      "Grid computing tập trung vào chia sẻ tài nguyên phân tán giữa nhiều tổ chức hoặc hệ thống, còn cloud computing nhấn mạnh việc cung cấp tài nguyên theo dạng dịch vụ, có khả năng tự phục vụ, co giãn nhanh và đo lường mức sử dụng.",
  },
  {
    id: 17,
    chapter: "Benefits and Challenges",
    question: "Utility computing là gì?",
    answer:
      "Utility computing là ý tưởng cung cấp tài nguyên tính toán giống như dịch vụ tiện ích, trong đó người dùng sử dụng tài nguyên theo nhu cầu và trả phí dựa trên lượng tài nguyên đã dùng.",
  },
  {
    id: 18,
    chapter: "Benefits and Challenges",
    question: "Metering và billing trong cloud có ý nghĩa gì?",
    answer:
      "Metering là quá trình đo lường mức sử dụng tài nguyên của người dùng, còn billing là quá trình tính phí dựa trên dữ liệu sử dụng đó.",
  },
  {
    id: 19,
    chapter: "Benefits and Challenges",
    question: "Lợi ích chính của cloud computing là gì?",
    answer:
      "Các lợi ích chính gồm giảm chi phí đầu tư, tăng khả năng mở rộng, truy cập từ mọi nơi, triển khai nhanh, sử dụng tài nguyên hiệu quả hơn, hỗ trợ pay-as-you-use và giảm gánh nặng quản trị hệ thống.",
  },
  {
    id: 20,
    chapter: "Benefits and Challenges",
    question: "Những thách thức lớn của cloud computing là gì?",
    answer:
      "Các thách thức lớn gồm bảo mật, quyền riêng tư, phụ thuộc nhà cung cấp, tính sẵn sàng của dịch vụ, tuân thủ pháp lý, khả năng di chuyển dữ liệu và độ tin cậy của kết nối mạng.",
  },
  {
    id: 21,
    chapter: "Benefits and Challenges",
    question: "Cloud computing có giống Internet không?",
    answer:
      "Không hoàn toàn giống. Internet là hạ tầng kết nối giúp truy cập dịch vụ, còn cloud computing là mô hình cung cấp tài nguyên tính toán và phần mềm thông qua hạ tầng mạng đó.",
  },
  {
    id: 22,
    chapter: "Cloud Computing Model",
    question: "NIST model mô tả cloud computing như thế nào?",
    answer:
      "NIST model mô tả cloud computing bằng các đặc tính cốt lõi, các mô hình dịch vụ, các mô hình triển khai và một kiến trúc tham chiếu gồm các vai trò như cloud consumer, provider, broker, auditor và carrier.",
  },
  {
    id: 23,
    chapter: "Cloud Computing Model",
    question: "Các đặc tính quan trọng của cloud model theo NIST là gì?",
    answer:
      "Các đặc tính quan trọng gồm on-demand self-service, broad network access, resource pooling, rapid elasticity và measured service.",
  },
  {
    id: 24,
    chapter: "Cloud Computing Model",
    question: "On-demand self-service nghĩa là gì?",
    answer:
      "On-demand self-service nghĩa là người dùng có thể tự yêu cầu và sử dụng tài nguyên cloud khi cần mà không phải chờ nhà cung cấp can thiệp thủ công cho từng yêu cầu.",
  },
  {
    id: 25,
    chapter: "Cloud Computing Model",
    question: "Resource pooling trong cloud là gì?",
    answer:
      "Resource pooling là việc nhà cung cấp gom nhiều tài nguyên vật lý và ảo thành các pool dùng chung, sau đó phân bổ động cho nhiều người dùng theo nhu cầu.",
  },
  {
    id: 26,
    chapter: "Cloud Computing Model",
    question: "Rapid elasticity có ý nghĩa gì?",
    answer:
      "Rapid elasticity là khả năng mở rộng hoặc thu hẹp tài nguyên nhanh chóng theo nhu cầu, khiến người dùng có cảm giác tài nguyên gần như không giới hạn.",
  },
  {
    id: 27,
    chapter: "Cloud Computing Model",
    question: "Measured service có vai trò gì trong cloud?",
    answer:
      "Measured service giúp theo dõi, kiểm soát và báo cáo mức sử dụng tài nguyên, từ đó hỗ trợ tính phí, tối ưu tài nguyên và minh bạch trong sử dụng dịch vụ.",
  },
  {
    id: 28,
    chapter: "Cloud Computing Model",
    question: "Các mô hình triển khai cloud chính là gì?",
    answer: "Các mô hình triển khai chính gồm private cloud, public cloud, community cloud và hybrid cloud.",
  },
  {
    id: 29,
    chapter: "Cloud Computing Model",
    question: "Private cloud là gì?",
    answer:
      "Private cloud là môi trường cloud được dùng riêng cho một tổ chức, có thể đặt tại nội bộ doanh nghiệp hoặc được vận hành bởi bên thứ ba.",
  },
  {
    id: 30,
    chapter: "Cloud Computing Model",
    question: "Public cloud là gì?",
    answer:
      "Public cloud là môi trường cloud do nhà cung cấp cloud vận hành và cung cấp cho nhiều khách hàng qua Internet theo hình thức dịch vụ dùng chung.",
  },
  {
    id: 31,
    chapter: "Cloud Computing Model",
    question: "Hybrid cloud là gì?",
    answer:
      "Hybrid cloud là mô hình kết hợp từ hai hoặc nhiều môi trường cloud khác nhau, ví dụ private cloud và public cloud, cho phép dữ liệu hoặc ứng dụng có thể phối hợp giữa các môi trường.",
  },
  {
    id: 32,
    chapter: "Cloud Computing Services",
    question: "Ba mô hình dịch vụ cloud chính là gì?",
    answer:
      "Ba mô hình dịch vụ cloud chính là Infrastructure-as-a-Service, Platform-as-a-Service và Software-as-a-Service, thường được gọi là IaaS, PaaS và SaaS.",
  },
  {
    id: 33,
    chapter: "Cloud Computing Services",
    question: "IaaS là gì?",
    answer:
      "IaaS là dịch vụ cung cấp tài nguyên hạ tầng ảo như máy chủ, lưu trữ, mạng và bộ xử lý để người dùng tự triển khai hệ điều hành, ứng dụng và cấu hình cần thiết.",
  },
  {
    id: 34,
    chapter: "Cloud Computing Services",
    question: "PaaS là gì?",
    answer:
      "PaaS là dịch vụ cung cấp môi trường phát triển và triển khai ứng dụng, bao gồm runtime, middleware, công cụ phát triển và các dịch vụ nền tảng, giúp lập trình viên tập trung vào ứng dụng thay vì quản lý hạ tầng.",
  },
  {
    id: 35,
    chapter: "Cloud Computing Services",
    question: "SaaS là gì?",
    answer:
      "SaaS là dịch vụ cung cấp phần mềm hoàn chỉnh qua Internet, người dùng chỉ cần truy cập và sử dụng ứng dụng mà không cần cài đặt hoặc quản lý hạ tầng phía sau.",
  },
  {
    id: 36,
    chapter: "Cloud Computing Services",
    question: "SPI model trong cloud là gì?",
    answer:
      "SPI model là cách gọi chung ba lớp dịch vụ SaaS, PaaS và IaaS. Trong mô hình này, SaaS thường nằm trên PaaS, PaaS nằm trên IaaS, còn IaaS dựa trên tài nguyên vật lý.",
  },
  {
    id: 37,
    chapter: "Security Reference Model",
    question: "Vì sao bảo mật là vấn đề quan trọng trong cloud computing?",
    answer:
      "Bảo mật quan trọng vì dữ liệu, ứng dụng và tài nguyên của người dùng được xử lý trên hạ tầng do bên thứ ba quản lý, làm phát sinh lo ngại về kiểm soát truy cập, quyền riêng tư, tuân thủ và độ tin cậy.",
  },
  {
    id: 38,
    chapter: "Security Reference Model",
    question: "Cloud consumer và cloud provider chia sẻ trách nhiệm bảo mật như thế nào?",
    answer:
      "Trách nhiệm bảo mật phụ thuộc vào mô hình dịch vụ. Với IaaS, người dùng chịu nhiều trách nhiệm hơn đối với hệ điều hành và ứng dụng; với SaaS, nhà cung cấp chịu nhiều trách nhiệm hơn vì họ quản lý phần lớn stack dịch vụ.",
  },
  {
    id: 39,
    chapter: "Resource Virtualization",
    question: "Virtualization là gì?",
    answer:
      "Virtualization là kỹ thuật tạo ra phiên bản ảo của tài nguyên vật lý như máy chủ, hệ điều hành, lưu trữ hoặc mạng, giúp nhiều môi trường độc lập có thể chạy trên cùng một hạ tầng vật lý.",
  },
  {
    id: 40,
    chapter: "Resource Virtualization",
    question: "Hypervisor là gì?",
    answer:
      "Hypervisor, hay Virtual Machine Monitor, là lớp phần mềm cho phép tạo, quản lý và chạy nhiều máy ảo trên cùng một máy chủ vật lý.",
  },
  {
    id: 41,
    chapter: "Resource Virtualization",
    question: "Full virtualization và para-virtualization khác nhau như thế nào?",
    answer:
      "Full virtualization mô phỏng đầy đủ phần cứng để hệ điều hành khách chạy gần như không cần chỉnh sửa, còn para-virtualization yêu cầu hệ điều hành khách nhận biết môi trường ảo hóa và tương tác tối ưu hơn với hypervisor.",
  },
  {
    id: 42,
    chapter: "Resource Pooling, Sharing and Provisioning",
    question: "Resource provisioning trong cloud là gì?",
    answer:
      "Resource provisioning là quá trình cấp phát tài nguyên như máy ảo, bộ nhớ, lưu trữ hoặc mạng cho người dùng hoặc ứng dụng theo nhu cầu.",
  },
  {
    id: 43,
    chapter: "Resource Pooling, Sharing and Provisioning",
    question: "Over-provisioning và under-provisioning khác nhau như thế nào?",
    answer:
      "Over-provisioning là cấp phát tài nguyên nhiều hơn nhu cầu thực tế gây lãng phí, còn under-provisioning là cấp phát thiếu tài nguyên khiến hệ thống chậm hoặc không đáp ứng được tải.",
  },
  {
    id: 44,
    chapter: "Scaling in the Cloud",
    question: "Scaling trong cloud là gì?",
    answer:
      "Scaling là quá trình tăng hoặc giảm tài nguyên hệ thống để đáp ứng sự thay đổi của workload, giúp ứng dụng duy trì hiệu năng và tối ưu chi phí.",
  },
  {
    id: 45,
    chapter: "Scaling in the Cloud",
    question: "Vertical scaling và horizontal scaling khác nhau như thế nào?",
    answer:
      "Vertical scaling là tăng sức mạnh cho một máy hoặc tài nguyên hiện có, ví dụ thêm CPU hoặc RAM. Horizontal scaling là thêm nhiều máy hoặc instance cùng loại để cùng xử lý tải.",
  },
  {
    id: 46,
    chapter: "Scaling in the Cloud",
    question: "Vì sao horizontal scaling được xem là hướng cloud-native hơn?",
    answer:
      "Horizontal scaling phù hợp với cloud vì có thể thêm hoặc bớt nhiều instance linh hoạt, hỗ trợ phân tán tải, tăng khả năng chịu lỗi và phù hợp với mô hình tài nguyên theo nhu cầu.",
  },
  {
    id: 47,
    chapter: "Scaling in the Cloud",
    question: "Auto-scaling là gì?",
    answer:
      "Auto-scaling là cơ chế tự động tăng hoặc giảm tài nguyên dựa trên điều kiện như CPU usage, số lượng request, độ trễ hoặc các chỉ số workload khác.",
  },
  {
    id: 48,
    chapter: "Scaling in the Cloud",
    question: "Cloud bursting là gì?",
    answer:
      "Cloud bursting là chiến lược trong đó hệ thống chính chạy trên môi trường nội bộ hoặc private cloud, nhưng khi tải tăng vượt khả năng xử lý thì workload được chuyển thêm sang public cloud.",
  },
  {
    id: 49,
    chapter: "Capacity Planning",
    question: "Capacity planning trong cloud computing là gì?",
    answer:
      "Capacity planning là quá trình dự đoán và chuẩn bị lượng tài nguyên cần thiết để hệ thống đáp ứng workload mong muốn, đồng thời tránh thiếu tài nguyên hoặc lãng phí tài nguyên.",
  },
  {
    id: 50,
    chapter: "Load Balancing",
    question: "Load balancing trong cloud có vai trò gì?",
    answer:
      "Load balancing phân phối request đến nhiều server hoặc instance để tránh quá tải, tăng hiệu năng, tăng độ sẵn sàng và giúp hệ thống sử dụng tài nguyên hiệu quả hơn.",
  },
];
