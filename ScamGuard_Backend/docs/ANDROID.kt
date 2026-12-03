// Đoạn khai báo Retrofit để bạn Android đối chiếu hợp đồng API.
// Thêm package theo dự án của nhóm, cùng dependencies Retrofit và Gson converter.
import com.google.gson.annotations.SerializedName
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST
import retrofit2.http.Query

data class ClientResponse(
    @SerializedName("client_id") val clientId: String,
    @SerializedName("access_token") val accessToken: String
)

data class SmsRequest(
    @SerializedName("request_id") val requestId: String,
    val text: String,
    val sender: String? = null
)

data class ScanRecord(
    val id: Long,
    @SerializedName("request_id") val requestId: String,
    @SerializedName("scan_type") val scanType: String,
    val content: String,
    val sender: String?,
    @SerializedName("analysis_status") val analysisStatus: String,
    @SerializedName("risk_level") val riskLevel: String?,
    @SerializedName("risk_score") val riskScore: Int?,
    val reasons: List<String>,
    val engine: String,
    @SerializedName("created_at") val createdAt: String
)

data class HistoryResponse(
    val items: List<ScanRecord>,
    @SerializedName("next_before_id") val nextBeforeId: Long?
)

interface ScamGuardApi {
    @POST("api/v1/clients")
    suspend fun registerClient(): ClientResponse

    @POST("api/v1/sms")
    suspend fun saveSms(
        @Header("Authorization") authorization: String,
        @Body payload: SmsRequest
    ): ScanRecord

    @POST("api/v1/scans/sms")
    suspend fun scanSms(
        @Header("Authorization") authorization: String,
        @Body payload: SmsRequest
    ): ScanRecord

    @GET("api/v1/scans/history")
    suspend fun history(
        @Header("Authorization") authorization: String,
        @Query("limit") limit: Int = 20,
        @Query("before_id") beforeId: Long? = null
    ): HistoryResponse
}

// Gọi trong coroutine của Android, với Retrofit baseUrl kết thúc bằng "/".
// val client = api.registerClient()
// val request = SmsRequest(java.util.UUID.randomUUID().toString(), "SMS thử nghiệm")
// val saved = api.saveSms("Bearer ${client.accessToken}", request)
// Lưu accessToken để gọi lại lịch sử. Giữ requestId khi retry cùng request.
// Đây là mẫu tích hợp, chưa được biên dịch cùng dự án Android của nhóm.
