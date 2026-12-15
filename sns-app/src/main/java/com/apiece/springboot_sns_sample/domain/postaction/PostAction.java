package com.apiece.springboot_sns_sample.domain.postaction;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(
        name = "post_actions",
        uniqueConstraints = @UniqueConstraint(name = "post_actions_once", columnNames = {"user_id", "post_id", "action"}),
        indexes = @Index(name = "post_actions_sync", columnList = "recorded_at, id")
)
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class PostAction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Column(name = "post_id", nullable = false)
    private Long postId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private PostActionType action;

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false, columnDefinition = "timestamp(6) default (now() at time zone 'UTC')")
    private LocalDateTime createdAt;

    @Column(name = "recorded_at", nullable = false, insertable = false, updatable = false, columnDefinition = "timestamp(6) default (now() at time zone 'UTC')")
    private LocalDateTime recordedAt;

    public static PostAction create(Long userId, Long postId, PostActionType action) {
        PostAction postAction = new PostAction();
        postAction.userId = userId;
        postAction.postId = postId;
        postAction.action = action;
        return postAction;
    }
}
