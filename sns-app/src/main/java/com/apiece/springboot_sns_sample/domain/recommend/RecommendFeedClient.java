package com.apiece.springboot_sns_sample.domain.recommend;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.time.Duration;
import java.util.List;

@Component
public class RecommendFeedClient {

    private final RestClient restClient;

    public RecommendFeedClient(RestClient.Builder builder, @Value("${recommend.feed-base-url}") String baseUrl) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofMillis(500));
        factory.setReadTimeout(Duration.ofSeconds(2));
        restClient = builder.baseUrl(baseUrl).requestFactory(factory).build();
    }

    public Feed get(long userId) {
        return restClient.get().uri("/internal/feeds/{userId}", userId).retrieve().body(Feed.class);
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Feed(boolean ready, @JsonProperty("post_ids") List<Long> postIds) {
    }
}
