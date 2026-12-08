package com.apiece.springboot_sns_sample.controller;

import com.apiece.springboot_sns_sample.api.TimelineResponse;
import com.apiece.springboot_sns_sample.api.post.PostResponse;
import com.apiece.springboot_sns_sample.config.auth.AuthUser;
import com.apiece.springboot_sns_sample.domain.post.PostService;
import com.apiece.springboot_sns_sample.domain.recommend.RecommendFeedService;
import com.apiece.springboot_sns_sample.domain.user.User;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
public class RecommendController {

    private final RecommendFeedService recommendFeedService;
    private final PostService postService;

    @GetMapping("/api/v1/recommend")
    public TimelineResponse get(@AuthUser User user) {
        var posts = postService.enrichWithUserContext(recommendFeedService.get(user.getId()), user);
        return new TimelineResponse(posts.stream().map(PostResponse::from).toList(), null, false);
    }
}
